param([ValidateSet("Enable","Disable")][string]$Action)
$ErrorActionPreference = "Stop"
$exe = Join-Path $PSScriptRoot "NWNMovablePanels.exe"
$startup = Join-Path ([Environment]::GetFolderPath("Startup")) "NWN Movable Panels.lnk"
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($startup)
if ((Test-Path -LiteralPath $startup) -and ($link.TargetPath -ne $exe -or $link.Arguments -ne "--watch")) {
    throw "Another shortcut already exists at $startup"
}
if ($Action -eq "Disable") {
    if (Test-Path -LiteralPath $startup) { Remove-Item -LiteralPath $startup }
    Write-Output "NWN Movable Panels disabled. An active game will keep its settings until exit."
} else {
    if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Missing NWNMovablePanels.exe" }
    $check = Start-Process -FilePath $exe -ArgumentList "--check" -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -Wait -PassThru
    if ($check.ExitCode -ne 0) { throw "Check mods/NWNMovablePanels location and Steam NWN:EE 89.8193.37-17 x64." }
    $link.TargetPath = $exe
    $link.WorkingDirectory = $PSScriptRoot
    $link.Arguments = "--watch"
    $link.Description = "Start Movable Panels when Neverwinter Nights is active"
    $link.Save()
    Start-Process -FilePath $exe -ArgumentList "--watch" -WorkingDirectory $PSScriptRoot -WindowStyle Hidden
    Write-Output "NWN Movable Panels enabled."
}
