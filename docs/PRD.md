# Product Requirements Document (PRD) — KlikConvert

- **Version**: 0.1.0 (MVP)
- **Status**: Draft — Approved for Implementation
- **License**: MIT
- **Primary Owner**: Narwastu Dwi Nilan Bara' Allo

---

## 1. Problem Statement

People submitting official documents to strict web portals (government hiring such as SSCASN/CPNS, HR systems, universities, banks) repeatedly hit silent or cryptic upload rejections:

1. **Hidden PDF payloads**: Mobile scanner apps (e.g., Adobe Scan) embed hidden attachments such as `/EmbeddedFile` (`pageEntities.json`), XML metadata (`<?xpacket`), or empty `/AcroForm` tags that trigger *"file is corrupted or contains disallowed content"*.
2. **File size and format friction**: Portals enforce strict per-slot caps (e.g., `JPG ≤ 700 KB`, `PDF ≤ 1000 KB`) and rotate scanned pages unpredictably.
3. **Privacy risk of online tools**: Most users resort to free web converters (e.g., iLovePDF), uploading sensitive PII (ID cards, diplomas, medical certificates, signed letters) to third-party servers.
4. **Accidental signature corruption**: Re-rendering or compressing PDFs that already contain a valid digital signature or e-Meterai silently invalidates them.

---

## 2. Vision & Goals

**Vision**: One local-first, offline right-click menu (`Convert to ▸`) that works across **Linux, Windows, and macOS** — zero terminal knowledge needed for end users, zero cloud uploads.

### Goals (v0.1.0 MVP)
- Perform every conversion and sanitization **100% locally and offline**.
- Expose common actions directly in the OS **right-click context menu** (headless, no heavy GUI window).
- Never overwrite or destroy original user files by default.
- Protect digitally signed / e-Meterai PDFs automatically before modifying them.
- Keep conversion logic strictly decoupled from OS UI adapters so Windows and macOS can reuse the exact same core engine.

### Non-Goals (Out of Scope for v0.1.0)
- No standalone desktop GUI window (drag-and-drop preview UI is deferred to post-MVP if validated).
- No cloud backend, user accounts, or telemetry.
- No AI/LLM calls in the core conversion pipeline (optional AI smart-rename/audit is Phase 3, opt-in only).
- No editing of PDF body text or annotations.

---

## 3. Target Users

| Persona | Need | Pain Point |
| :--- | :--- | :--- |
| **Job / CPNS Applicant** | Prep KTP, diploma, health cert, and application letter fast | Cryptic upload errors, size caps, privacy worries |
| **Office / Admin Worker** | Quick PDF ↔ image conversions and merging batches | Switching between browser tabs and online tools |
| **Developer / Power User** | Reliable scriptable tool with tests and clean CLI | Unreliable ad-hoc one-liners and broken metadata |

---

## 4. Functional Requirements (v0.1.0 MVP)

| ID | Requirement | Acceptance Criteria |
| :--- | :--- | :--- |
| **FR-1** | **PDF Inspection & Signature Guard** | Validates PDF magic bytes, reports page count, size, rotation, risky tags (`/EmbeddedFile`, `/AcroForm`, `/JavaScript`, XML metadata), and detects digital signatures via `pdfsig`. Blocks destructive cleaning on signed PDFs unless `--force` is specified. |
| **FR-2** | **PDF Sanitizer (`clean`)** | Rebuilds non-signed PDFs into clean PDF 1.4 without `/EmbeddedFile`, `/AcroForm`, `/Metadata`, or JavaScript while keeping visual content upright and legible. |
| **FR-3** | **PDF → Image (`pdf-to-jpg`, `pdf-to-png`)** | Honors PDF `/Rotate` so scans render upright. Supports `--max-kb` target with adaptive quality/DPI downscaling until file size fits under the cap. |
| **FR-4** | **PDF Compress (`compress`)** | Reduces non-signed PDF size under `--max-kb` (default `1000 KB`) using clean re-rendering with safe minimum readability floor. |
| **FR-5** | **Image → Image / PDF (`img-to-img`, `img-to-pdf`)** | Converts between `JPG`, `PNG`, `WebP`, and `PDF`. Automatically converts alpha channels cleanly to RGB on white background when exporting to `JPG` or `PDF`. |
| **FR-6** | **Merge (`merge`)** | Combines multiple selected PDFs and/or images into a single ordered PDF file. |
| **FR-7** | **Non-Destructive Output & Notifications** | Never overwrites input files (`_clean`, `_compressed`, `_merged`, numeric suffix `_2` on collision). Emits native desktop notifications on completion or error when invoked from the OS menu. |

---

## 5. Non-Functional Requirements

- **Privacy**: Zero outbound network calls. Files stay strictly on local disk.
- **Security**: No `shell=True` subprocess calls (argument arrays only); input validation via magic bytes; safe handling of spaces and special characters in filenames.
- **Reliability**: Clear exit codes (`0` success, non-zero failure with actionable error message) and automated `unittest` coverage for every core operation.
- **Portability**: Core logic stays OS-agnostic; platform adapters remain thin wrappers calling `klikconvert.core.cli`.
- **Performance**: Typical 1–2 page scan conversion finishes in `< 3 seconds` on standard laptop hardware.

---

## 6. Phased Roadmap

| Phase | Scope | Deliverables |
| :--- | :--- | :--- |
| **Phase 1 (v0.1.0 — Current)** | Core engine + Linux GNOME Nautilus | `core/` CLI, `unittest` suite, Nautilus Scripts installer, `nautilus-python` extension |
| **Phase 2 (v0.2.0)** | Cross-platform distribution | Self-contained binary builds (PyInstaller + GitHub Actions), KDE Dolphin `.desktop`, Windows Explorer context menu, macOS Finder Quick Action |
| **Phase 3 (v0.3.0)** | Smart portal profiles & optional AI | Preset profiles (e.g., SSCASN slot presets), opt-in AI auto-rename & requirement checklist |

---

## 7. Success Metrics

- `0` corrupted or silently overwritten source files.
- `100%` pass rate across automated core test cases (sanitize, rotation, target-KB cap, merge, signature guard, collision-safe naming).
- Sanitized Adobe Scan test PDF contains zero `/EmbeddedFile`, `/AcroForm`, or `<?xpacket` markers and stays under `1000 KB`.
