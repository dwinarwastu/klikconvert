# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.1] - 2026-12-21

### Fixed
- Avoid passing unrecognized `--reveal` flag from Nautilus adapter on `portal-check` and accept `--reveal` safely in `cli.py`.
- Use token-boundary regex for PDF marker detection so subsetted font names like `/AAAAAA+LiberationSerif` or `/JSTest` no longer trigger false-positive `/AA` or `/JS` flags.

## [0.3.0] - 2026-12-21

### Added
- `portal-check` CLI command and desktop dialog (`zenity` with `notify-send` fallback) evaluating strict upload readiness (`READY` / `WARN` / `FAIL`: magic bytes, filename length `<= 100`, hidden PDF tags, e-Meterai/signature warning, size caps, rotation, and scanned PDF detection).
- Automatic scan-only warning notification when running `pdf-to-word` on PDFs without a selectable text layer.
- `Portal Check` action in GNOME Nautilus, KDE Dolphin, Windows Explorer, and macOS Finder adapters.
- `Office → PDF` and `Merge to PDF` parity across KDE Dolphin and macOS Finder adapters, plus `Office → PDF` in Windows Explorer.

## [0.2.0] - 2026-12-21

### Changed
- Migrated core PDF backend (`inspect`, `convert`, `sanitize`, `merge`, `split`, `rotate`) from `poppler-utils` to `PyMuPDF` (`pymupdf>=1.24`), eliminating external `poppler` dependencies across OSes.
- `split` and `rotate` are now lossless vector operations via `PyMuPDF` (no rasterization, smaller and sharper files).
- Digital signature / e-Meterai guard now checks signatures cross-platform via `PyMuPDF` widgets and PDF `/ByteRange`+`/Sig` markers, with `pdfsig` as an additional check when available.
- Expanded CI matrix in `.github/workflows/ci.yml` to `ubuntu-latest`, `macos-latest`, and `windows-latest`.

### Added
- KDE Dolphin service menu (`adapters/linux/kde/klikconvert.desktop`, `install_dolphin.sh`).
- Windows 10/11 Explorer HKCU context menu scripts (`adapters/windows/install_context_menu.ps1`, `uninstall_context_menu.ps1`).
- macOS Finder Quick Actions installer (`adapters/macos/install_quick_actions.sh`).
- PyInstaller cross-platform release workflow (`.github/workflows/release.yml`).

## [0.1.0] - 2026-12-21

### Added
- Product Requirements Document (`docs/PRD.md`), architecture guide with ADRs (`docs/ARCHITECTURE.md`), `SECURITY.md`, `CONTRIBUTING.md`, and MIT `LICENSE`.
- OS-agnostic core engine (`klikconvert/core/`):
  - `inspect` (magic bytes, PDF metadata/tag scan, `pdfsig` signature status, `--json`).
  - `clean` & `compress` (pure PDF 1.4 rebuild stripping `/EmbeddedFile`, `/AcroForm`, XML metadata, and JS).
  - `pdf-to-jpg` (with adaptive `--max-kb`), `pdf-to-png`, `img-to-pdf`, `img-to-img` (`jpg`, `png`, `webp`).
  - `office-to-pdf` via headless LibreOffice with isolated temp profile.
  - `pdf-to-word` (`.docx`) via optional `pdf2docx`.
  - `split` (one PDF per page via `pdfseparate`), `rotate` (`90°`/`180°`/`270°`), and `merge` (PDFs + images).
- Digital signature / e-Meterai guard protecting signed PDFs from accidental modification on `clean`, `compress`, and `rotate`.
- Cross-platform `reveal_in_file_manager` helper (`--reveal`) using Freedesktop `FileManager1.ShowItems` (with `nautilus --select` fallback and `0.35s` `inotify` settle delay), plus Windows/macOS stubs.
- Clean, concise top-level GNOME Nautilus extension (`adapters/linux/klikconvert_nautilus.py`) and fallback Scripts installer (`adapters/linux/install_scripts.sh`).
- Automated `unittest` suite (`14` tests) and GitHub Actions CI workflow (`.github/workflows/ci.yml`).
