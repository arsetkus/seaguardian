$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force build | Out-Null
$zigPath = Join-Path (Get-Location) '.tools\ziglang\zig.exe'
if (Test-Path -LiteralPath $zigPath) {
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path (Get-Location) '.tools\zig-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path (Get-Location) '.tools\zig-local'
    & $zigPath c++ -std=c++17 -O2 -Wall -Wextra engine/main.cpp -o build/seaguardian.exe
} elseif (Get-Command g++ -ErrorAction SilentlyContinue) {
    & g++ -std=c++17 -O2 -Wall -Wextra -pthread engine/main.cpp -o build/seaguardian.exe
} elseif (Get-Command cl -ErrorAction SilentlyContinue) {
    & cl /std:c++17 /EHsc /W4 engine/main.cpp /Fe:build/seaguardian.exe /Fo:build/main.obj
} else {
    throw 'Install a C++17 compiler, or run: python -m pip install --target .tools ziglang'
}
if ($LASTEXITCODE -ne 0) { throw 'C++ build failed' }
& .\build\seaguardian.exe --self-test
if ($LASTEXITCODE -ne 0) { throw 'Engine scenario checks failed' }
