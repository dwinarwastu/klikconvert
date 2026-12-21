param(
    [Parameter(Mandatory = $false)]
    [string]$ExePath = "$PSScriptRoot\klikconvert.exe"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ExePath)) {
    throw "klikconvert.exe not found at '$ExePath'. Download it from GitHub Releases or pass -ExePath."
}

$resolvedExe = (Resolve-Path $ExePath).Path
$pdfRoot = "HKCU:\Software\Classes\SystemFileAssociations\.pdf\shell\KlikConvert"

New-Item -Path $pdfRoot -Force | Out-Null
Set-ItemProperty -Path $pdfRoot -Name "MUIVerb" -Value "Convert to"
Set-ItemProperty -Path $pdfRoot -Name "SubCommands" -Value ""

$pdfActions = @(
    @{ Id = "01_Word"; Label = "Word (.docx)"; Args = 'pdf-to-word "%1" --reveal' },
    @{ Id = "02_JPG"; Label = "JPG"; Args = 'pdf-to-jpg "%1" --reveal' },
    @{ Id = "03_JPG700"; Label = "JPG (<= 700 KB)"; Args = 'pdf-to-jpg "%1" --max-kb 700 --reveal' },
    @{ Id = "04_PNG"; Label = "PNG"; Args = 'pdf-to-png "%1" --reveal' },
    @{ Id = "05_Compress"; Label = "Compress (<= 1 MB)"; Args = 'compress "%1" --max-kb 1000 --reveal' },
    @{ Id = "06_Clean"; Label = "Clean Metadata"; Args = 'clean "%1" --reveal' },
    @{ Id = "07_Split"; Label = "Split Pages"; Args = 'split "%1" --reveal' },
    @{ Id = "08_RotateR"; Label = "Rotate 90 Right"; Args = 'rotate "%1" 90 --reveal' },
    @{ Id = "09_RotateL"; Label = "Rotate 90 Left"; Args = 'rotate "%1" 270 --reveal' }
)

foreach ($action in $pdfActions) {
    $key = "$pdfRoot\shell\$($action.Id)"
    $cmdKey = "$key\command"
    New-Item -Path $cmdKey -Force | Out-Null
    Set-ItemProperty -Path $key -Name "MUIVerb" -Value $action.Label
    Set-ItemProperty -Path $cmdKey -Name "(Default)" -Value "`"$resolvedExe`" $($action.Args)"
}

$imgExts = @(".jpg", ".jpeg", ".png", ".webp")
foreach ($ext in $imgExts) {
    $imgRoot = "HKCU:\Software\Classes\SystemFileAssociations\$ext\shell\KlikConvert"
    New-Item -Path $imgRoot -Force | Out-Null
    Set-ItemProperty -Path $imgRoot -Name "MUIVerb" -Value "Convert to"
    Set-ItemProperty -Path $imgRoot -Name "SubCommands" -Value ""

    $imgActions = @(
        @{ Id = "01_PDF"; Label = "PDF"; Args = 'img-to-pdf "%1" --reveal' },
        @{ Id = "02_JPG"; Label = "JPG"; Args = 'img-to-img "%1" jpg --reveal' },
        @{ Id = "03_PNG"; Label = "PNG"; Args = 'img-to-img "%1" png --reveal' },
        @{ Id = "04_WebP"; Label = "WebP"; Args = 'img-to-img "%1" webp --reveal' }
    )
    foreach ($action in $imgActions) {
        $key = "$imgRoot\shell\$($action.Id)"
        $cmdKey = "$key\command"
        New-Item -Path $cmdKey -Force | Out-Null
        Set-ItemProperty -Path $key -Name "MUIVerb" -Value $action.Label
        Set-ItemProperty -Path $cmdKey -Name "(Default)" -Value "`"$resolvedExe`" $($action.Args)"
    }
}

Write-Host "Installed KlikConvert context menu for current user (HKCU)."
Write-Host "On Windows 11, click 'Show more options' (Shift+F10) to access classic shell menus."
