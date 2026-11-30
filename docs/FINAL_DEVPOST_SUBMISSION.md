# SeaGuardian — final copy-ready Devpost package

Prepared 1 December 2026 WIB. Local draft only; no form saved or submitted.
Copy the field text below; resolve every PENDING item before final submission.
Entrant proposed: Arset Kusnadi, individual developer. ARKUS is not represented as an incorporated entity.

## Project name

SeaGuardian — QNX-Based Intelligent Marine Safety System

**Tagline:** When Every Second Matters.

## Elevator pitch

A QNX 8.0 marine safety prototype that detects missing simulated operator
signals, latches emergencies and enforces guarded recovery, with a local vessel
simulator, dashboard and incident replay.

## Inspiration

A small vessel can become dangerous when its operator is no longer able to
control it. A remote dashboard cannot substitute for a local decision loop,
and missing radio data is not proof that someone is overboard. We wanted to
make that uncertainty visible and demonstrate a careful, testable path from
missing signals to a latched emergency and controlled recovery. We started
with software evidence before attempting real marine hardware.

## What it does

SeaGuardian receives simulated operator heartbeat and vessel telemetry. It
validates message sequences, freshness and coordinates, warns after three
seconds without heartbeat and latches an emergency after six. Manual SOS
requests the same simulated output path. Sensor faults remain visible without
erasing the emergency. A host simulator models deceleration and acknowledgment;
recovery requires fresh healthy inputs, stationary speed, authorization and a
one-second verification window enforced by the controller.

The browser displays QNX-generated state, supports fault injection, records
incidents and offers read-only replay. Separate browser profiles have isolated
controllers and recordings. Actual transport failure clears live health and
position rather than leaving old healthy data on screen.

## How we built it

The safety-critical decision logic executes in the **QNX guest**, not in browser
JavaScript: `Engine::event` and `Engine::tick` in `engine/main.cpp` handle input
validation, heartbeat deadlines, sensor freshness, SOS, emergency latching,
acknowledgment and recovery guards. The monotonic control loop runs even when
the browser stops polling or the simulator stops sending input, provided the
controller and VM remain alive. Independent bounded stdout/audit writer queues
reduce sink blocking in that loop. An I/O stall produces a runtime fault; stdin
EOF requests an emergency record and exits with an explicit degraded code.

QNX SDP 8.0 / GCC 12.2 cross-compiles the executable. `qnx/selftest.build`
and `qnx/live.sh` build/launch a custom x86_64 guest under QEMU TCG. Python's
standard library provides the localhost HTTP service, vessel simulator, serial
adapter and SQLite recordings; the frontend uses plain JavaScript, CSS and SVG.
Windows Job Objects own QEMU children before creation and prevent orphan guests
after forced adapter termination.

QNX matters because it is the actual execution environment for the local
controller and custom boot image. We use portable C++/POSIX-compatible facilities;
we do not claim native QNX message passing, resource managers, safety-certified
execution or worst-case real-time guarantees. AI coding assistance supported
development; no AI service is in the runtime safety loop.

## Challenges we ran into

We had to prove that the engine ran on QNX rather than merely presenting a QNX
badge. We built a minimal boot image and retained target console evidence.
Emergency latching, telemetry faults and acknowledgment needed separate rules
so a sensor failure could not accidentally clear an incident. Slow logging also
threatened timer progression: a real blocked-pipe test exposed C++ input reads
flushing the blocked output stream. Untying those streams and moving sink I/O
to independent queues fixed that interaction. VM ownership and stale browser
responses required explicit lifecycle and replay/pause handling.

## Accomplishments that we're proud of

We cross-compiled and executed the controller on QNX 8.0 and verified complete
HTTP-to-QNX safety scenarios. Mission 02 passed eight host tests, two actual
QNX HTTP suites, five QNX lifecycle tests, a dashboard DOM harness and guest
self-test/EOF scenarios. Twenty guest heartbeat-loss trials observed emergency
at 6000–6019 ms from the last accepted heartbeat (median 6010, p95 6018 ms).
These are warm QEMU guest-clock observations, not physical actuator latency or
a worst-case bound. We also preserved the original work and prepared a source
release without proprietary SDK/runtime binaries.

## What we learned

A nominal timer is only one part of a reliability argument. Input/output
coupling, stale UI state, child-process ownership and recovery preconditions
all change what a demonstration can honestly claim. Heartbeat loss with a live
controller is different from a terminated VM; no software continues protecting
a vessel after its execution environment has stopped. Repeatable failure tests
and explicit boundaries make those distinctions reviewable.

## What's next for SeaGuardian

The English 2:45 demonstration and actual-QNX rehearsal are complete locally. Future research could
evaluate marine-rated presence sensing, independent alarms/watchdogs, power
resilience and vessel-specific safe responses with qualified marine engineers.
Physical wearable/camera/infrared integration, propulsion control, fleet
management and AI incident assistance are not implemented features.

## Technologies used

QNX OS / SDP 8.0; q++ GCC 12.2; mkifs/custom boot buildfile; QEMU 11.0.0 TCG;
C++17; Python 3 / sqlite3; JavaScript, HTML, CSS and SVG; Windows Job Objects;
Git; unittest; Node.js test harness; optional Zig/CMake host build tools.

## Competition category (owner confirmation pending)

**Automotive & Mobility** — proposed because the application concerns vessel
operation and operator safety in a mobility setting. This is our category-fit
interpretation, not organizer confirmation. Select exactly one category after
owner review. Do not claim Open-Source Contribution & Ports: this is not a port
of an identified upstream project. No optional bonus prize is selected yet.


## Submission links and media

- GitHub field: [PUBLIC_GITHUB_URL_PENDING_OWNER_APPROVAL]
  Intended destination: https://github.com/arsetkus/seaguardian
- YouTube field: [PUBLIC_YOUTUBE_URL_PENDING_CHANNEL_CONFIRMATION_AND_APPROVAL]
- Cover: `docs/assets/mission-04/devpost-cover.png` (1600×900).
- Actual screenshots: `docs/assets/mission-04/normal.png`, `warning.png`,
  `emergency.png`, `recovery.png`, `replay.png` (1920×1080 each).
- Video: selected 165-second Michael master; English captions and narration.
  The QNX serial segment is a labeled viewer of genuine captured output,
  not a native-window recording. All sensors, movement and outputs are simulated.
- No website deployment is supplied. Testing uses source and local QEMU.

## Testing instructions (copy-ready)

Use Windows x64/PowerShell, Python 3, your own legally licensed QNX SDP 8.0
Windows/x86_64 toolchain, and the complete QEMU Windows payload. Obtain these
independently; the repository contains no SDK, runtime, executable or IFS image.
Follow `docs/REPRODUCING.md` for SDK environment, acquisition and detailed tests.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build-qnx-image.ps1
python -B scripts/run-qnx-selftest.py
powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1
```

Open http://127.0.0.1:8765 and wait for QNX ENGINE and healthy inputs. Arm the
simulation. Cruise at 12 kn. Disable output ACK and trigger SOS: EMERGENCY must
latch. Invalid GPS must not erase it. Restore GPS/ACK, wait for SAFE_STATE and
stationary healthy inputs, then request recovery: RECOVERY lasts one second.
Pause heartbeat with telemetry fresh: WARNING after 3 s; EMERGENCY after 6 s.
Restore heartbeat and perform guarded recovery. Inspect read-only replay and
return to live. Ctrl+C stops the local server and its guests.

Automated host/QNX/lifecycle/DOM commands are in the reproduction guide; host
reference mode is explicitly labeled and is not QNX execution proof. Historical
validated data is under `docs/evidence/public/`. No fresh benchmark is claimed
for submission packaging; validated runtime source is `fa829b5`.

## Known limitations (copy-ready)

Research prototype only. No physical sensor/wearable/camera, real propulsion
control, safety certification, guaranteed hard real-time performance, field
deployment or guaranteed accident prevention. A stopped VM cannot act, and the
emergency latch does not survive restart. Measured guest-QEMU timing is not a
physical actuator or worst-case bound. See `docs/KNOWN_LIMITATIONS.md`.

## Development and AI disclosure (copy-ready, owner must attest dates)

The recovered project was significantly developed during the competition period:
QNX build/guest execution, reliability hardening, failure tests, reproduction,
and presentation evidence were prepared in November–December 2026. The fresh
public repository is a release snapshot, not a recreated development history.
Earlier private work is preserved. The owner must confirm the actual creation
and significant-update dates before making this declaration.

AI coding assistance was used under the owner's direction. Generic synthetic
English narration was generated offline with Kokoro Michael (`am_michael`).
No AI API is in the runtime safety loop. No voice cloning, stock music or
fabricated application interface/test output is used.

## Declarations and final checks — do not auto-accept

- PENDING: owner confirms age/residence, individual entrant status, registration,
  conflicts, sponsor-support exclusions and development-period eligibility.
- Rights/MIT: already explicitly approved by Arset Kusnadi in Mission 03;
  third-party SDK/tools retain their separate terms.
- PENDING: owner selects Automotive & Mobility (recommended fit; not organizer ruling).
- PENDING: exact public source, media and publication actions approved separately.
- PENDING: replace both URL placeholders; verify signed-out access and MIT detection.
- PENDING: owner reviews actual form declarations and submits personally or
  explicitly authorizes submission. Do not assert unchecked declarations.
- Preserve free judging access and do not remove the reviewed source/video.
- See the local FINAL_PUBLICATION_CHECKLIST for the staged publication procedure.

Rules rechecked 1 December 2026: [official rules](https://qnx.devpost.com/rules)
and [event overview](https://qnx.devpost.com/). Internal target: 13 December.
