# KlikConvert

> Local-first, privacy-safe right-click document converter & PDF sanitizer — **zero uploads, zero terminal needed for end users**.

[![CI](https://github.com/dwinarwastu/klikconvert/actions/workflows/ci.yml/badge.svg)](https://github.com/dwinarwastu/klikconvert/actions/workflows/ci.yml)
![Status](https://img.shields.io/badge/status-v0.1.0_ready-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20(planned)%20%7C%20macOS%20(planned)-lightgrey)

## Why KlikConvert?

Submitting documents to strict portals (government recruitment such as SSCASN/CPNS, HR systems, universities) often fails because:
- Mobile scanner apps (e.g., Adobe Scan) attach hidden `/EmbeddedFile` JSON payloads (`pageEntities.json`), `/AcroForm`, or XML metadata that trigger *"file corrupted or disallowed content"*.
- Portals enforce strict size/format caps (`JPG ≤ 700 KB`, `PDF ≤ 1000 KB`) and expose broken PDF `/Rotate` orientation.
- Online converters force users to upload sensitive PII (ID cards, diplomas, signed letters) to third-party servers.
- Naive compression silently destroys digital signatures and **e-Meterai**.

**KlikConvert** solves these directly from your file manager's right-click menu — completely offline, with automatic file reveal when conversion finishes.

## Features (v0.1.0)

Context-aware **`Convert to ▸`** menu in GNOME Files (Nautilus):

| Selection | Actions |
| :--- | :--- |
| **Single `.pdf`** | `Word (.docx)`¹, `JPG`, `JPG (≤ 700 KB)`, `PNG`, `Compress (≤ 1 MB)`, `Clean Metadata`, `Split Pages`, `Rotate 90° Right`, `Rotate 90° Left` |
| **Single Office file** (`.docx`, `.doc`, `.odt`, `.rtf`, `.xlsx`, `.xls`, `.ods`, `.pptx`, `.ppt`, `.odp`) | `PDF` (via headless LibreOffice with isolated temp profile) |
| **Single image** (`.jpg`, `.jpeg`, `.png`, `.webp`) | `PDF`, `JPG`, `PNG`, `WebP` (auto-transposes EXIF, flattens alpha to white) |
| **Multiple PDFs / images** | `Merge to PDF` |

¹ *`Word (.docx)` uses `pdf2docx` and works best on clean digital PDFs with selectable text; scanned or heavily styled PDFs may require manual cleanup.*

Built-in safety & UX:
- **e-Meterai / Digital Signature Guard**: Inspects PDFs with `pdfsig` before cleaning, compressing, or rotating, blocking modification by default unless `--force` is passed.
- **Auto-Reveal in File Manager**: Highlights the output file directly in Files after conversion (`org.freedesktop.FileManager1.ShowItems` with `nautilus --select` fallback; Windows/macOS paths prepared).
- **Non-Destructive by Default**: Always saves a new file beside the source (`_clean`, `_compressed`, `_merged`, `_page1`, `_2`, ...).
- **Magic-Byte Validation & Safe Subprocesses**: Rejects disguised extensions (e.g., renamed JPGs) and invokes all external binaries with `shell=False`.

## Documentation

- [Product Requirements Document (PRD)](docs/PRD.md)
- [Architecture & Decisions](docs/ARCHITECTURE.md)
- [Security & Privacy Policy](SECURITY.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## Quick Start (Linux — GNOME Nautilus)

### Requirements
- Python `3.10+`
- `poppler-utils` (`pdftoppm`, `pdfinfo`, `pdfsig`, `pdfunite`, `pdfseparate`)
- `libreoffice` (`soffice`) for Office → PDF
- `nautilus-python` for top-level `Convert to ▸` submenu
- Optional: `libnotify` (`notify-send`) for desktop notifications

### Install Extension

```bash
git clone https://github.com/dwinarwastu/klikconvert.git
cd klikconvert

# Optional venv for pdf2docx (Word .docx export)
uv venv .venv
uv pip install --python .venv/bin/python pillow pdf2docx

# Install GNOME Nautilus top-level extension
sudo dnf install -y nautilus-python   # Fedora (use apt/pacman on Debian/Arch)
bash adapters/linux/install_extension.sh
nautilus -q
```

*(Prefer zero extra system packages? Run `bash adapters/linux/install_scripts.sh` to install under **Right-click → Scripts → KlikConvert** instead.)*

### Run CLI Directly

```bash
.venv/bin/python -m klikconvert.core.cli inspect scan.pdf
.venv/bin/python -m klikconvert.core.cli clean scan.pdf
.venv/bin/python -m klikconvert.core.cli compress scan.pdf --max-kb 1000
.venv/bin/python -m klikconvert.core.cli pdf-to-jpg scan.pdf --max-kb 700
.venv/bin/python -m klikconvert.core.cli pdf-to-word digital.pdf
.venv/bin/python -m klikconvert.core.cli office-to-pdf document.docx
.venv/bin/python -m klikconvert.core.cli split multi.pdf
.venv/bin/python -m klikconvert.core.cli rotate scan.pdf 90
.venv/bin/python -m klikconvert.core.cli merge doc1.pdf photo.jpg
```

### Run Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Roadmap

| Phase | Target | Status |
| :--- | :--- | :--- |
| **v0.1.0** | Core CLI engine + tests + CI + Linux GNOME Nautilus extension | Ready |
| **v0.2.0** | `PyMuPDF` backend migration + standalone binaries + KDE Dolphin, Windows Explorer, macOS Finder adapters | Planned |
| **v0.3.0** | Portal presets (e.g., SSCASN slot rules) + scan detection warnings + optional local AI parser | Planned |

## License

MIT — see [LICENSE](LICENSE).
