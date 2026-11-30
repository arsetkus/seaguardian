param(
    [string]$QnxRoot = (Join-Path $env:USERPROFILE 'qnx800'),
    [ValidateSet('x86_64', 'aarch64le')]
    [string]$Architecture = 'x86_64'
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$sdkRoot = (Resolve-Path -LiteralPath $QnxRoot).Path.Replace('\', '/')
$env:QNX_TARGET = "$sdkRoot/target/qnx"
$env:QNX_HOST = "$sdkRoot/host/win64/x86_64"
$env:QNX_CONFIGURATION = (Join-Path $env:USERPROFILE '.qnx').Replace('\', '/')
$env:QNX_CONFIGURATION_EXCLUSIVE = $env:QNX_CONFIGURATION
$env:PATH = "$env:QNX_HOST/usr/bin;$sdkRoot/host/common/bin;$env:PATH"
$compilerPath = "$env:QNX_HOST/usr/bin/q++.exe"
if (!(Test-Path -LiteralPath $compilerPath)) { throw "QNX compiler not found: $compilerPath" }
$outputDirectory = "build/qnx-$Architecture"
New-Item -ItemType Directory -Force $outputDirectory | Out-Null
& $compilerPath "-Vgcc_nto$Architecture" -std=c++17 -O2 -Wall -Wextra engine/main.cpp -o "$outputDirectory/seaguardian"
if ($LASTEXITCODE -ne 0) { throw 'QNX cross-compilation failed' }
Write-Host "Built $outputDirectory/seaguardian for QNX $Architecture. Run --self-test on a QNX target."
