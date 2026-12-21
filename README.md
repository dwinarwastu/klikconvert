<div align="center">

# KlikConvert

**Local-first, privacy-safe right-click document converter & PDF sanitizer.**

Zero uploads. Zero watermarks. Zero terminal required for end users.

[![CI](https://github.com/dwinarwastu/klikconvert/actions/workflows/ci.yml/badge.svg)](https://github.com/dwinarwastu/klikconvert/actions/workflows/ci.yml)
![Release](https://img.shields.io/badge/release-v0.3.1-brightgreen)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/license-MIT-blue)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey)

[Features](#features) · [Quick Start](#quick-start) · [CLI](#cli-usage) · [Documentation](#documentation) · [Roadmap](#roadmap)

<br><br>

<img src="docs/assets/menu.png" alt="KlikConvert right-click menu in GNOME Files" width="620" />

</div>

---

## Overview

Strict web portals (government hiring such as SSCASN/CPNS, HR systems, universities) routinely reject mobile-scanned PDFs because of hidden `/EmbeddedFile` payloads (`pageEntities.json`), `/AcroForm` tags, oversized files, or broken `/Rotate` metadata — while free online converters force users to upload sensitive PII to third-party servers.

**KlikConvert** puts fast, offline conversion and portal-safe PDF cleanup directly into your file manager's right-click menu (**`Convert to ▸`**).

---

## Features

| Selection | Right-Click Actions |
| :--- | :--- |
| **Single `.pdf`** | `Word (.docx)`¹ · `JPG` · `JPG (≤ 700 KB)` · `PNG` · `Compress (≤ 1 MB)` · `Clean Metadata` · `Portal Check` · `Split Pages` · `Rotate 90° Right` · `Rotate 90° Left` |
| **Single Office file** (`.docx`, `.doc`, `.odt`, `.rtf`, `.xlsx`, `.xls`, `.ods`, `.pptx`, `.ppt`, `.odp`) | `PDF` *(headless LibreOffice with isolated profile)* |
| **Single image** (`.jpg`, `.jpeg`, `.png`, `.webp`) | `PDF` · `JPG` · `PNG` · `WebP` · `Portal Check` *(EXIF auto-orient, alpha flattened to white)* |
| **Multiple PDFs / images** | `Merge to PDF` |

<sub>¹ Powered by <code>pdf2docx</code>; best suited for clean digital PDFs with selectable text. Scanned or complex-layout PDFs may need manual adjustment.</sub>

### Built-In Safety & UX

- **100% Offline & Private** — files never leave your machine; no accounts, analytics, or telemetry.
- **e-Meterai / Signature Guard** — inspects PDFs with `pdfsig` before cleaning, compressing, or rotating, blocking edits by default to keep digital signatures valid.
- **Auto-Reveal & Non-Destructive Output** — highlights finished files directly in your file manager (`org.freedesktop.FileManager1.ShowItems` with `nautilus --select` fallback) and never overwrites original files (`_clean`, `_compressed`, `_merged`, `_page1`, `_2`).
- **Safe Core Execution** — validates inputs by magic bytes (rejects disguised extensions) and executes external binaries with `shell=False`.

---

## Quick Start

Prebuilt standalone binaries for **Linux**, **Windows**, and **macOS** are published on [GitHub Releases](https://github.com/dwinarwastu/klikconvert/releases/latest) — no Python installation required for Windows/macOS users.

### Linux — GNOME Files (Nautilus)

```bash
git clone https://github.com/dwinarwastu/klikconvert.git
cd klikconvert

# Install Python venv (includes PyMuPDF, Pillow, and optional pdf2docx for Word export)
uv venv .venv
uv pip install --python .venv/bin/python pillow pymupdf pdf2docx

# Enable top-level Convert to ▸ submenu (Fedora example; use apt/pacman on Debian/Arch)
sudo dnf install -y nautilus-python
bash adapters/linux/install_extension.sh
nautilus -q
```

> **Zero-install fallback:** Run `bash adapters/linux/install_scripts.sh` to install under **Right-click → Scripts → KlikConvert** without installing `nautilus-python`.

### Linux — KDE Dolphin

Download the Linux binary from [Releases](https://github.com/dwinarwastu/klikconvert/releases/latest), place it on your `PATH` (e.g., `~/.local/bin/klikconvert`), and run:

```bash
chmod +x ~/.local/bin/klikconvert
bash adapters/linux/kde/install_dolphin.sh
```

### Windows (10 / 11)

1. Download `klikconvert.exe` from [Releases](https://github.com/dwinarwastu/klikconvert/releases/latest).
2. Place it beside `adapters/windows/install_context_menu.ps1` (or pass `-ExePath`).
3. Run in PowerShell *(no Administrator rights required)*:

```powershell
powershell -ExecutionPolicy Bypass -File .\adapters\windows\install_context_menu.ps1
```

> On Windows 11, right-click a file → **Show more options** (`Shift+F10`) → **Convert to**.  
> To uninstall: `powershell -ExecutionPolicy Bypass -File .\adapters\windows\uninstall_context_menu.ps1`.

### macOS (Finder Quick Actions)

1. Download the macOS binary from [Releases](https://github.com/dwinarwastu/klikconvert/releases/latest).
2. Make it executable and install the Quick Actions:

```bash
chmod +x /path/to/klikconvert
bash adapters/macos/install_quick_actions.sh /path/to/klikconvert
```

> Right-click a file in Finder → **Quick Actions** → **KlikConvert - ...**.

### Optional System Tools

- **LibreOffice (`soffice`)** — required only for **Office → PDF** (`.docx`, `.xlsx`, `.pptx`, `.odt`, `.rtf`).
- **`libnotify` (`notify-send`)** — optional on Linux for desktop completion notifications.

---

## CLI Usage

```bash
.venv/bin/python -m klikconvert.core.cli inspect scan.pdf --json
.venv/bin/python -m klikconvert.core.cli portal-check scan.pdf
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

---

## Documentation

| Document | Purpose |
| :--- | :--- |
| [docs/PRD.md](docs/PRD.md) | Problem statement, requirements (FR-1 to FR-7), non-goals, and metrics |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System diagram, module boundaries, ADRs, and packaging strategy |
| [SECURITY.md](SECURITY.md) | Privacy guarantee, built-in safety controls, and disclosure policy |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Local setup, coding conventions, and commit guidelines |
| [CHANGELOG.md](CHANGELOG.md) | Release history |

---

## Roadmap

| Version | Scope | Status |
| :--- | :--- | :--- |
| **v0.1.0** | Initial core CLI engine, `14` automated tests, CI, GNOME Nautilus extension | Released |
| **v0.2.0** | `PyMuPDF` backend (lossless split/rotate, no `poppler`), KDE / Windows / macOS adapters, cross-platform CI & PyInstaller release workflow | Released |
| **v0.3.0** | `Portal Check` inspector, scan-only warning for `Word (.docx)`, full adapter parity (`Office → PDF`, `Merge`, `Portal Check` across GNOME/KDE/Windows/macOS) | Released |

---

## License

Released under the [MIT License](LICENSE).
