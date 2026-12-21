$ErrorActionPreference = "SilentlyContinue"

$extensions = @(
    ".pdf", ".jpg", ".jpeg", ".png", ".webp",
    ".docx", ".doc", ".odt", ".rtf", ".xlsx", ".xls", ".ods", ".pptx", ".ppt", ".odp"
)
foreach ($ext in $extensions) {
    $path = "HKCU:\Software\Classes\SystemFileAssociations\$ext\shell\KlikConvert"
    if (Test-Path $path) {
        Remove-Item -Path $path -Recurse -Force
    }
}

Write-Host "Removed KlikConvert context menu entries from HKCU."
