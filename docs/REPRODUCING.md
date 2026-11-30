# Reproducing SeaGuardian

This is a local research/hackathon prototype. Obtain tools legally yourself;
the source release supplies no SDK, license key, tool bundle or boot image.

## Supported environment

Verified: Windows x64 / PowerShell, Python 3.13.15, QNX SDP 8.0 Windows host tools
and GCC 12.2 target compiler, QEMU 11.0.0 TCG pc/max, two vCPUs and 512 MiB RAM.
Host builds used Zig 0.17.1; JS tests used Node v24.18.0. Source minimums are
Python 3.10+ and C++17; other versions/platforms have not been revalidated.
Windows forced-kill child cleanup uses Job Objects. ARM execution is unverified.

## 1. Obtain source and legal tool access

After owner-approved publication the intended source command is:

```powershell
git clone https://github.com/arsetkus/seaguardian.git
Set-Location seaguardian
```

Until then use the owner-provided local source candidate. Mission 03 does not
claim the target repository is available publicly. A source-only candidate has
no original private Git history; the full provenance runner requires a local Git
checkout/commit because it invokes git rev-parse.

Install Python, and optionally Git/Node, from their official distributions.
The Python server has **no pip application dependencies**; it uses the standard
library, including sqlite3. The dashboard has no npm dependency install step.

### QNX SDP 8.0

Visit [Get QNX](https://www.qnx.com/getqnx), sign into/create a myQNX account,
request the appropriate SDP 8.0 license, personally accept its agreement and
deploy it to your development account. Use QNX Software Center to install
**QNX SDP 8.0 for Windows**, including x86_64 target tools/runtime components.
Software Center manages local SDK packages/licenses; it is not the application
server. Default SDK root: `$env:USERPROFILE\qnx800`.

Follow the [official acquisition guide](https://www.qnx.com/developers/docs/qnxeverywhere/introduction.html)
and [license options](https://qnx.software/en/developers/get-started/qnx-everywhere/licensing).
Use your own license. Commercial use and redistribution need separate review;
no runtime redistribution authorization is assumed in this project.

### QEMU for Windows

Use the Windows provider linked by the [official downloads page](https://www.qemu.org/download/).
Place the complete payload under `.tools/qemu/`, including DLLs and firmware;
`.tools/qemu/qemu-system-x86_64.exe` must exist. The validated package was
`qemu-w64-setup-20260422.exe`, QEMU 11.0.0.

Optional `python scripts/fetch-qemu.py` downloads/verifies that pinned package
against published SHA512; it does not install/extract it. It needs internet
and writes `.tools/downloads/qemu-verified.exe`. Skip it when QEMU already exists.
No dependency installation/download is performed by the demonstration itself.

## 2. QNX environment and compiler check

Build scripts configure SDK variables in their own PowerShell process. To check
manually in your current shell:

```powershell
$qnxRoot = Join-Path $env:USERPROFILE 'qnx800'
$env:QNX_HOST = "$qnxRoot/host/win64/x86_64"
$env:QNX_TARGET = "$qnxRoot/target/qnx"
$env:QNX_CONFIGURATION = Join-Path $env:USERPROFILE '.qnx'
$env:QNX_CONFIGURATION_EXCLUSIVE = $env:QNX_CONFIGURATION
$env:PATH = "$env:QNX_HOST/usr/bin;$qnxRoot/host/common/bin;$env:PATH"
& "$env:QNX_HOST/usr/bin/q++.exe" -V
```

Expect gcc_ntox86_64 among targets (12.2.0 in the verified SDK). Listing targets
does not prove license availability; successful compilation does. Do not share
license contents or keys when troubleshooting.

## 3. Build/run the host reference

The script selects `.tools/ziglang/zig.exe`, then g++, then MSVC. With an existing
C++17 compiler, just build. An optional way to provision the compiler yourself:

```powershell
python -m pip install --target .tools ziglang==0.17.1
powershell -ExecutionPolicy Bypass -File scripts/build.ps1
powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1 -Mode host
```

The build invokes `build/seaguardian.exe --self-test`; expect PASS/exit 0.
The dashboard must say HOST REFERENCE. This is not QNX execution evidence.
A CMake 3.16+ route is also provided, but was not revalidated in Mission 03:

```powershell
cmake -S . -B build/cmake
cmake --build build/cmake --config Release
ctest --test-dir build/cmake -C Release --output-on-failure
```

## 4. Build the QNX executable and IFS images

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build-qnx.ps1
powershell -ExecutionPolicy Bypass -File scripts/build-qnx-image.ps1
```

The image build also invokes the executable build; the first command is useful
for checking compilation separately. For a custom SDK root:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build-qnx-image.ps1 -QnxRoot 'E:\SDKs\qnx800'
```

Outputs: `build/qnx-x86_64/seaguardian`, `selftest.ifs` and `live.ifs`. Images
include licensed SDK components and remain local/ignored. Buildfiles/scripts
require LF newlines; repository attributes specify them.

## 5. Boot QEMU and launch the dashboard

```powershell
# Direct serial console: guest self-test + timer/EOF; stops its own VM:
python -B scripts/run-qnx-selftest.py
# Long-running localhost application, with a live guest per browser profile:
powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1
```

The runner writes `logs/qnx-selftest.log` and a JSON summary. Expect QNX platform
identity, self-test exit 0, timer expected exit 4 and TESTS_PASSED. Engine exit 4
is deliberate degraded stdin-EOF shutdown; the successful Python runner exits 0.

The launcher starts a localhost-only Python HTTP server. Opening the page starts
the live adapter/guest: QEMU TCG, serial loopback socket, two vCPUs, 512 MiB and
no NIC. `qnx/live.sh` launches the C++ engine. No cloud QNX server is involved.

Open **http://127.0.0.1:8765**; use the exact printed address. Wait for QNX ENGINE,
healthy sensors and STARTUP, then Arm simulation. `-Port 9000` changes the local
port; `-Rebuild` rebuilds images. Ctrl+C stops the server/guests. End session
releases a VM. Default capacity is three profiles; tabs in one profile share it.

## 6. Automated tests

```powershell
$env:SG_TEST_MODE = 'host'
python -B -m unittest discover -s tests -v
node --check app/web/app.js
node tests/frontend_state.test.js
$env:SG_TEST_MODE = 'qnx'
python -B -m unittest discover -s tests -p test_demo.py -v
python -B -m unittest discover -s tests -p test_lifecycle.py -v
Remove-Item Env:SG_TEST_MODE
```

Host discovery executes eight tests and skips five QNX-specific lifecycle
tests; run those separately with SG_TEST_MODE=qnx. The dashboard DOM harness is
not a browser inspection. Tests terminate only their own processes. Runtime
logs may contain account paths and must be reviewed before sharing.

To measure new guest timing, choose a nonexistent directory:

```powershell
python -B scripts/measure_heartbeat.py --samples 20 --output .recovery/new-timing
```

The full Mission 02 pipeline is `python -B scripts/mission02_verify.py --phase final`
in a Git checkout. It builds/tests and repeats 20 trials, taking several minutes.
Its version capture assumes the default SDK and local Zig/QEMU locations;
the broader build scripts support custom SDK/compiler routes separately.
New raw pipeline runs are ignored by publication policy. Sanitize before sharing.

## 7. Scenarios and troubleshooting

Follow [the guided sequence](VIDEO_SCRIPT.md) and [control reference](DEMO_GUIDE.md).
Disable output ACK before SOS to hold EMERGENCY. Enable ACK, wait for SAFE_STATE,
restore healthy stationary inputs, request recovery and wait for NORMAL.
Heartbeat restoration alone cannot clear the latch.

| Symptom | Action |
|---|---|
| q++ missing | Confirm Windows host SDK installation/root; use -QnxRoot |
| License error | Deploy your own license through Software Center |
| BOOTING persists | Inspect ignored bridge-errors, qemu-launch, qnx-console and adapter-status files for that run |
| QEMU/DLL failure | Keep the entire payload and firmware, not only the executable |
| Port occupied | Use -Port 9000; do not stop unrelated processes |
| Action rejected | Check state, fresh HB/TEL, link, ACK and stationary speed |
| Slots full | End a session or wait for its 15-minute API inactivity expiry |
| UNKNOWN/DISCONNECTED | Start New simulation; no actions continue after VM death |
| Replay controls disabled | Replay is read-only; Return to live |
| Test build path missing | Build first; binaries are not distributed |
| Windows Job Object denied | Adapter fails before VM creation; inspect host restrictions without bypassing security |

Mission 03 reproduces a clean source workspace with an existing licensed SDK
and shared existing tool binaries. It does not prove a fresh OS installation,
fresh downloads or new-user license provisioning. See the reproduction summary.
