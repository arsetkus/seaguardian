# SeaGuardian â€” QNX-Based Intelligent Marine Safety System

**When Every Second Matters.**

A research and hackathon prototype with a **C++ safety engine running on QNX
8.0 inside QEMU**, a local vessel simulator and a browser dashboard. All
presence signals, GPS, vessel motion and actuator outputs are simulated.
This is not a certified marine safety system.

## The problem

If a small-vessel operator becomes separated from the helm or cannot respond,
a dashboard alone cannot make the vessel safe. A local controller needs to
recognize missing signals, retain emergency state and distinguish unreliable
telemetry from proof of an incident. The appropriate response depends on the
vessel; SeaGuardian simulates the output rather than controlling propulsion.

## The proposed solution

SeaGuardian demonstrates the control path: validate presence and telemetry,
escalate missing heartbeat, latch an emergency, request a simulated safety
output, require acknowledgment and enforce guarded recovery. The dashboard
explains current state and supports incident replay. It does not make the
controller's timing or recovery decisions.

## Why QNX matters

`engine/main.cpp` is cross-compiled using QNX SDP 8.0 and executes in the QNX
guest. `Engine::event` and `Engine::tick` implement sequence validation, sensor
freshness, heartbeat deadlines, SOS, emergency latching, ACK/recovery guards and
a one-second recovery window. The guest loop progresses without dashboard
requests or new simulator events while the VM remains alive.

`qnx/selftest.build` defines a custom boot image; `qnx/live.sh` launches the
actual controller. The implementation uses portable C++/POSIX-compatible
facilities on QNX, not native QNX message passing or a resource manager. QNX
provides the target RTOS/process environment; QEMU results do not establish
worst-case real-time guarantees or certification of this application.

## Architecture

![Implemented architecture and simulation boundaries](docs/assets/architecture.svg)

```mermaid
flowchart LR
    UI[Browser dashboard] <-->|Local HTTP| HOST[Python server + vessel simulator]
    HOST --> DB[(SQLite recording)]
    HOST <-->|Versioned events / JSON| BRIDGE[Per-session adapter]
    BRIDGE <-->|Loopback serial socket| QEMU[QEMU: QNX 8.0 guest]
    QEMU --> ENGINE[C++ safety engine]
    ENGINE --> AUDIT[Guest RAM audit]
```

The Windows host owns the simulator, HTTP service, recordings and VM lifecycle.
The QNX guest owns the safety state machine. Each browser profile gets an
isolated controller; tabs in the same profile share it. Default capacity is
three guests, each using 512 MiB guest RAM plus emulator overhead.

## Core features

- Explicit arming with fresh stationary inputs and manual SOS.
- Heartbeat WARNING at 3 seconds and latched EMERGENCY at 6 seconds.
- Invalid/stale GPS detection; sensor faults cannot erase a latched emergency.
- Simulated deceleration and explicit output acknowledgment.
- Recovery requires fresh presence/sensors, speed at most 0.5 kn, authorization
  and a one-second healthy verification window.
- UNKNOWN/DISCONNECTED display, pause, read-only replay and JSON export.
- Browser-scoped SQLite recordings and isolated sessions.
- Independent bounded stdout/audit queues and sink-stall fault detection.
- Windows ownership of QEMU children; tested boot abort and forced termination.

## Emergency state machine

```mermaid
stateDiagram-v2
    [*] --> STARTUP
    STARTUP --> NORMAL: ARM + fresh stationary inputs
    NORMAL --> WARNING: HB age >= 3 s, sensors fresh
    NORMAL --> SENSOR_FAULT: invalid or stale telemetry
    WARNING --> NORMAL: fresh HB and sensors
    SENSOR_FAULT --> NORMAL: fresh healthy inputs
    WARNING --> SENSOR_FAULT: telemetry stale
    SENSOR_FAULT --> WARNING: sensors restored, HB delayed
    NORMAL --> EMERGENCY: SOS / HB age >= 6 s / runtime I/O fault
    WARNING --> EMERGENCY: SOS / HB age >= 6 s
    SENSOR_FAULT --> EMERGENCY: SOS / HB age >= 6 s
    EMERGENCY --> SAFE_STATE: ACK and no runtime fault
    SAFE_STATE --> RECOVERY: authorized + healthy + stationary
    RECOVERY --> NORMAL: conditions held for 1 s
    RECOVERY --> EMERGENCY: recovery condition lost
```

SOS/runtime faults can also trip from startup or other states. Stdin EOF
latches `transport_eof`, attempts a bounded record drain and exits 4; it is a
shutdown path. Restart begins unarmed. See [protocol](docs/protocol.md) and
[known limitations](docs/KNOWN_LIMITATIONS.md) for the exact guards and boundaries.

## Installation and quick start

Verified: Windows x64 / PowerShell, Python 3.13.15, QNX SDP 8.0 / GCC 12.2.0,
QEMU 11.0.0 x86_64 TCG. Optional host compiler: Zig 0.17.1. JavaScript tests use
Node v24.18.0. Python 3.10+ is the source minimum; other versions/platforms have
not been revalidated in this mission.

1. Obtain your own legal [QNX SDP 8.0 access](https://www.qnx.com/getqnx), accept
   the applicable terms, deploy your license and install the Windows SDK using
   QNX Software Center. Default location: `$env:USERPROFILE\qnx800`.
2. Independently obtain the complete Windows QEMU payload and place it under
   `.tools/qemu/`, including DLLs and firmware.
3. From the source directory, build and launch:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build-qnx-image.ps1
powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1
```

Open **http://127.0.0.1:8765**. Wait for **QNX ENGINE Â· SIMULATED VESSEL** and
healthy inputs, then click **Arm simulation**. Ctrl+C stops the server and its
guests. `-Port 9000` selects another localhost port.

SDKs, license keys, QEMU, binaries and images are not supplied. See
[REPRODUCING.md](docs/REPRODUCING.md) for acquisition, SDK environment, host
builds, test commands, guest boot and troubleshooting. No domain is required
for this local demonstration.

## Demonstration scenarios

| Scenario | Actions | Expected behavior |
|---|---|---|
| Normal | Arm, then Cruise at 12 kn | NORMAL on QNX |
| SOS without ACK | Disable output ACK, trigger simulated SOS | EMERGENCY remains latched; output REQUESTED |
| Recovery | Enable ACK, wait for SAFE_STATE and healthy stationary inputs, request recovery | RECOVERY for at least 1 s, then NORMAL |
| Missing presence signal | Pause heartbeat after arming | WARNING at 3 s, emergency at 6 s |
| GPS fault | Fail GPS / stop updates / send invalid GPS | SENSOR_FAULT outside a latched emergency |
| Input-link outage | Disconnect simulator link; wait 7 s | Guest timer escalates; VM and serial socket remain alive |
| Actual transport failure | Run QNX lifecycle tests | Adapter stops, child reaped, live UI UNKNOWN; no action after VM death |
| Replay | Review recordings | Read-only recorded snapshot; live controller continues separately |

[Guided walkthrough and recording plan](docs/VIDEO_SCRIPT.md).

<details>
<summary>Actual application screenshots: NORMAL, EMERGENCY and read-only replay</summary>

These are unedited captures of the QNX-backed application in its actual
responsive layout; the coordinates are simulated.

![Actual QNX-backed normal operation, 1920Ã—1080](docs/assets/mission-04/normal.png)
![Actual heartbeat warning, 1920Ã—1080](docs/assets/mission-04/warning.png)
![Actual emergency with acknowledgment disabled, 1920Ã—1080](docs/assets/mission-04/emergency.png)
![Actual guarded recovery, 1920Ã—1080](docs/assets/mission-04/recovery.png)
![Actual read-only replay, 1920Ã—1080](docs/assets/mission-04/replay.png)

</details>

## Validated benchmarks

![Twenty measured QNX heartbeat-loss trials](docs/assets/heartbeat-benchmark.svg)

Mission 02 used one QNX 8.0 x86_64 guest under QEMU 11.0.0 TCG, two vCPUs,
512 MiB RAM. Twenty warm sequential trials measured **guest monotonic heartbeat
receipt â†’ emergency transition**, with fresh stationary telemetry and guarded
recovery between trials. p95 uses nearest rank.

| Samples | Minimum | Median | p95 | Maximum |
|---:|---:|---:|---:|---:|
| 20 | 6000 ms | 6010 ms | 6018 ms | 6019 ms |

Configured timeout: 6000 ms; observed overshoot: 0â€“19 ms. These are not host
wall-clock, browser, physical actuator or worst-case latency measurements.
Validated source: `fa829b5`. Host regression: 8 tests; actual QNX HTTP: 2 suites;
QNX lifecycle: 5 tests; guest self-test/EOF scenario and dashboard DOM harness
passed. Five QNX tests were explicitly skipped in host-only discovery.
See [sanitized results](docs/evidence/public/mission-02-summary.json) and
[actual QNX console excerpt](docs/evidence/public/qnx-console-excerpt.txt).

## Known limitations and future roadmap

This is a research/hackathon prototype, not production software or certified
marine safety equipment. No physical presence sensor, camera, infrared, wearable
or propulsion interface is integrated. The emergency latch does not survive
restart. Logging can lose records during overload; scheduling, allocation and
queue locks have no hard execution bounds. A dead VM cannot protect a vessel.

Near-term work is the video, reviewer rehearsal and submission package. Future
research may evaluate marine-rated presence sensing, independent watchdogs,
power resilience and vessel-specific safe responses with qualified engineering
review. Fleet features, anti-theft and AI incident assistance are future ideas,
not implemented features. [Full limitations](docs/KNOWN_LIMITATIONS.md).

## License, acknowledgments and submission status

Project-owned source is licensed under [MIT](LICENSE), copyright Â© 2026
**Arset Kusnadi**, following explicit owner approval in Mission 03. Third-party
components retain their terms; see [the inventory](docs/THIRD_PARTY_LICENSES.md).
ARKUS is not represented as an incorporated company. AI coding assistance was
used during development; no AI API participates in the runtime safety loop.

Thanks to QNX Everywhere for SDK access and documentation, and to QEMU, Python,
Zig, Node.js, Git and CMake contributors. No sponsorship or endorsement is
asserted. QNX boot configuration references the official minimal-image example.

Target repository: `https://github.com/arsetkus/seaguardian` (publication requires
separate approval). [Final Devpost package](docs/FINAL_DEVPOST_SUBMISSION.md) Â·
[checklist](docs/SUBMISSION_CHECKLIST.md) Â· [publication review](docs/PUBLICATION_REVIEW.md).
Internal deadline: **13 December 2026**. Mission 04 produced a local 2:45 English
video; public upload remains pending owner approval. See
[the final script](docs/VIDEO_FINAL_SCRIPT.md) and
[final checklist](docs/FINAL_SUBMISSION_CHECKLIST.md).
