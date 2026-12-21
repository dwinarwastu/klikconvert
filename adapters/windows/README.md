# Windows Adapter (Phase 2)

Planned integration for Windows 10/11 Explorer context menu:
- Classic context menu entries under `HKCU\Software\Classes\*\shell\KlikConvert`
- Optional MSIX sparse package for top-level Windows 11 modern context menu
- Invokes the standalone `klikconvert.exe` binary built via PyInstaller & GitHub Actions
