# Windows Adapter (Explorer Context Menu)

No administrator rights required — registers entries under `HKCU\Software\Classes\SystemFileAssociations`.

## Install

1. Download `klikconvert.exe` from GitHub Releases and place it alongside these scripts (or pass `-ExePath`).
2. Run in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\install_context_menu.ps1
```

On Windows 11, right-click a `.pdf` or image file and open **Show more options** (`Shift+F10`) → **Convert to**.

## Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall_context_menu.ps1
```
