# Architecture — KlikConvert

## 1. High-Level Design

KlikConvert uses a **Core Engine + Thin OS Adapters** architecture. All document logic lives in `klikconvert/core/`; OS integrations only forward selected file paths and display native notifications.

```mermaid
flowchart TD
    User["User (Right-Click File in OS)"] --> Linux["Linux Adapter (Nautilus)"]
    User --> Win["Windows Adapter (Explorer - Phase 2)"]
    User --> Mac["macOS Adapter (Finder - Phase 2)"]

    Linux --> CLI["klikconvert.core.cli"]
    Win --> CLI
    Mac --> CLI

    CLI --> Inspect["inspect.py (Magic Bytes + Tag Scan + Signature Guard)"]
    CLI --> Convert["convert.py (PDF <-> JPG/PNG/WebP)"]
    CLI --> Sanitize["sanitize.py (Clean PDF 1.4 Rebuild)"]
    CLI --> Merge["merge.py (PDF + Image Merge)"]
    Inspect --> Utils["utils.py (Safe Paths + Notify)"]
    Convert --> Utils
    Sanitize --> Utils
    Merge --> Utils
```

---

## 2. Module Responsibilities

| Module | Responsibility |
| :--- | :--- |
| `klikconvert/core/utils.py` | Safe non-destructive path generation, human-readable size formatting, tool lookup, desktop notification helper. |
| `klikconvert/core/inspect.py` | Magic-byte detection (`%PDF-`, JPEG, PNG, WebP), `pdfinfo` parsing, risky PDF marker scan (`/EmbeddedFile`, `/AcroForm`, `/JavaScript`, `/OpenAction`, `<?xpacket`), and digital signature check via `pdfsig`. |
| `klikconvert/core/convert.py` | Upright PDF rendering (`pdftoppm` respects `/Rotate`), adaptive DPI/quality loop for `--max-kb`, and `Pillow`-based image conversions with alpha-to-white flattening for `JPG`/`PDF`. |
| `klikconvert/core/sanitize.py` | Rebuilds non-signed PDFs by rasterizing pages cleanly and writing minimal PDF 1.4 via `Pillow`, removing hidden attachments, forms, XML metadata, and embedded scripts. |
| `klikconvert/core/merge.py` | Converts any image inputs to single-page PDFs in a temp directory, then joins all inputs cleanly via `pdfunite`. |
| `klikconvert/core/cli.py` | Stable argument interface (`inspect`, `clean`, `compress`, `pdf-to-jpg`, `pdf-to-png`, `img-to-pdf`, `img-to-img`, `merge`) with JSON output option for tooling. |

---

## 3. Architectural Decisions (ADR Summary)

### ADR-001: Headless Right-Click + Internal CLI (No GUI in v0.1.0)
- **Context**: Users want instant right-click conversions without opening a browser or heavyweight desktop app.
- **Decision**: Keep v0.1.0 headless. OS context menus invoke `klikconvert.core.cli` silently and show a desktop notification.
- **Trade-off**: Faster MVP and cross-platform portability; visual preview/drag-and-drop reorder is deferred.

### ADR-002: Clean Raster Rebuild for PDF Sanitization
- **Context**: Mobile scanner PDFs (e.g., Adobe Scan) attach private `/EmbeddedFile` JSON blobs (`pageEntities.json`) via `/AF` that standard tools like `pdfdetach` can miss, triggering portal upload rejections.
- **Decision**: For **non-signed** PDFs, rasterize pages upright via `pdftoppm` and emit minimal PDF 1.4 via `Pillow`.
- **Safety Gate**: Always check `pdfsig` first and refuse modification when digital signatures (such as e-Meterai) are present unless `--force` is explicitly provided.
- **Trade-off**: Invisible OCR text layers are intentionally stripped on rebuilt scans, guaranteeing zero hidden payloads and predictable output size.

### ADR-003: Non-Destructive Output by Default
- **Context**: Accidental overwrites of original scans or signed documents are unrecoverable.
- **Decision**: Write new files beside the input (`<stem>_clean.pdf`, `<stem>_compressed.pdf`, `<stem>_merged.pdf`) and append `_2`, `_3`, ... on collision.

---

## 4. Security & Privacy Model

- **Offline-only**: No HTTP clients or telemetry libraries in the core engine.
- **No shell interpolation**: Every external binary (`pdftoppm`, `pdfinfo`, `pdfsig`, `pdfunite`, `notify-send`) is invoked with `subprocess.run([...])` argument arrays.
- **Input validation**: Inspect file magic bytes before processing; do not blindly trust file extensions.
- **Temporary cleanup**: All intermediate PNG/PDF files live inside `tempfile.TemporaryDirectory()` and are cleaned automatically even on failure.

---

## 5. Cross-Platform Packaging Strategy (Phase 2)

| OS | Context Menu Mechanism | Binary Distribution |
| :--- | :--- | :--- |
| **Linux (GNOME)** | `nautilus-python` extension (`Convert to ▸`) or Nautilus Scripts | Standalone binary / `pipx` / distro package |
| **Linux (KDE)** | Dolphin Service Menu (`.desktop`) | Standalone binary |
| **Windows 10/11** | Registry context menu (`HKCU\Software\Classes\*\shell`) / MSIX sparse package | PyInstaller `.exe` + Inno Setup installer |
| **macOS** | Finder Quick Action (`.workflow`) | PyInstaller app bundle + DMG |

In Phase 2, swapping `poppler-utils` for bundled `PyMuPDF` (`fitz`) removes external system binary requirements for non-technical Windows/macOS users.
