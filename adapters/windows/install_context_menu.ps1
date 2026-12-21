param(
    [Parameter(Mandatory = $false)]
    [string]$ExePath = "$PSScriptRoot\klikconvert.exe"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ExePath)) {
    throw "klikconvert.exe not found at '$ExePath'. Download it from GitHub Releases or pass -ExePath."
}

$resolvedExe = (Resolve-Path $ExePath).Path

function Register-SubMenu($ext, $actions) {
    $root = "HKCU:\Software\Classes\SystemFileAssociations\$ext\shell\KlikConvert"
    New-Item -Path $root -Force | Out-Null
    Set-ItemProperty -Path $root -Name "MUIVerb" -Value "Convert to"
    Set-ItemProperty -Path $root -Name "SubCommands" -Value ""

    foreach ($action in $actions) {
        $key = "$root\shell\$($action.Id)"
        $cmdKey = "$key\command"
        New-Item -Path $cmdKey -Force | Out-Null
        Set-ItemProperty -Path $key -Name "MUIVerb" -Value $action.Label
        Set-ItemProperty -Path $cmdKey -Name "(Default)" -Value "`"$resolvedExe`" $($action.Args)"
    }
}

$pdfActions = @(
    @{ Id = "01_Word"; Label = "Word (.docx)"; Args = 'pdf-to-word "%1" --reveal' },
    @{ Id = "02_JPG"; Label = "JPG"; Args = 'pdf-to-jpg "%1" --reveal' },
    @{ Id = "03_JPG700"; Label = "JPG (<= 700 KB)"; Args = 'pdf-to-jpg "%1" --max-kb 700 --reveal' },
    @{ Id = "04_PNG"; Label = "PNG"; Args = 'pdf-to-png "%1" --reveal' },
    @{ Id = "05_Compress"; Label = "Compress (<= 1 MB)"; Args = 'compress "%1" --max-kb 1000 --reveal' },
    @{ Id = "06_Clean"; Label = "Clean Metadata"; Args = 'clean "%1" --reveal' },
    @{ Id = "07_PortalCheck"; Label = "Portal Check"; Args = 'portal-check "%1"' },
    @{ Id = "08_Split"; Label = "Split Pages"; Args = 'split "%1" --reveal' },
    @{ Id = "09_RotateR"; Label = "Rotate 90 Right"; Args = 'rotate "%1" 90 --reveal' },
    @{ Id = "10_RotateL"; Label = "Rotate 90 Left"; Args = 'rotate "%1" 270 --reveal' }
)
Register-SubMenu ".pdf" $pdfActions

$imgActions = @(
    @{ Id = "01_PDF"; Label = "PDF"; Args = 'img-to-pdf "%1" --reveal' },
    @{ Id = "02_JPG"; Label = "JPG"; Args = 'img-to-img "%1" jpg --reveal' },
    @{ Id = "03_PNG"; Label = "PNG"; Args = 'img-to-img "%1" png --reveal' },
    @{ Id = "04_WebP"; Label = "WebP"; Args = 'img-to-img "%1" webp --reveal' },
    @{ Id = "05_PortalCheck"; Label = "Portal Check"; Args = 'portal-check "%1"' }
)
foreach ($ext in @(".jpg", ".jpeg", ".png", ".webp")) {
    Register-SubMenu $ext $imgActions
}

$officeActions = @(
    @{ Id = "01_PDF"; Label = "PDF"; Args = 'office-to-pdf "%1" --reveal' }
)
foreach ($ext in @(".docx", ".doc", ".odt", ".rtf", ".xlsx", ".xls", ".ods", ".pptx", ".ppt", ".odp")) {
    Register-SubMenu $ext $officeActions
}

Write-Host "Installed KlikConvert context menu for current user (HKCU)."
Write-Host "On Windows 11, click 'Show more options' (Shift+F10) to access classic shell menus."
