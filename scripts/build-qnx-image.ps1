param([string]$QnxRoot = (Join-Path $env:USERPROFILE 'qnx800'))
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& "$PSScriptRoot/build-qnx.ps1" -QnxRoot $QnxRoot -Architecture x86_64
if ($LASTEXITCODE -ne 0) { throw 'QNX build failed' }
& "$env:QNX_HOST/usr/bin/mkifs.exe" -v qnx/selftest.build build/qnx-x86_64/selftest.ifs
if ($LASTEXITCODE -ne 0) { throw 'QNX image build failed' }
Write-Host 'Created build/qnx-x86_64/selftest.ifs'
# Reuse the verified boot layout and replace only the guest entry script.
$liveBuild = (Get-Content -LiteralPath qnx/selftest.build -Raw).Replace('run-tests.sh=qnx/run-tests.sh', 'run-tests.sh=qnx/live.sh')
[System.IO.File]::WriteAllText((Join-Path (Get-Location) 'build/qnx-x86_64/live.build'), $liveBuild)
& "$env:QNX_HOST/usr/bin/mkifs.exe" build/qnx-x86_64/live.build build/qnx-x86_64/live.ifs
if ($LASTEXITCODE -ne 0) { throw 'QNX live image build failed' }
Write-Host 'Created build/qnx-x86_64/live.ifs'
