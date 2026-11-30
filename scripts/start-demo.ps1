param(
    [ValidateSet('qnx','host')][string]$Mode = 'qnx',
    [int]$Port = 8765,
    [switch]$Rebuild
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if ($Mode -eq 'qnx') {
    if (!(Test-Path -LiteralPath '.tools/qemu/qemu-system-x86_64.exe')) {
        throw 'Portable QEMU is missing. See README.md for setup.'
    }
    if ($Rebuild -or !(Test-Path -LiteralPath 'build/qnx-x86_64/live.ifs')) {
        & "$PSScriptRoot/build-qnx-image.ps1"
    }
} elseif ($Rebuild -or !(Test-Path -LiteralPath 'build/seaguardian.exe')) {
    & "$PSScriptRoot/build.ps1"
}
Write-Host "Open http://127.0.0.1:$Port . Each browser profile gets its own simulation."
Write-Host 'Press Ctrl+C here to stop the server and all of its guest controllers.'
& python app/server.py --mode $Mode --port $Port
if ($LASTEXITCODE -ne 0) { throw 'SeaGuardian server stopped with an error' }
