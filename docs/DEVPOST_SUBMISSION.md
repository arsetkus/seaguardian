# SeaGuardian — Devpost submission draft

Draft only. No Devpost form has been submitted. Review date: 30 November 2026.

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

Finish the English demo video and reviewer rehearsal. Future research could
evaluate marine-rated presence sensing, independent alarms/watchdogs, power
resilience and vessel-specific safe responses with qualified marine engineers.
Physical wearable/camera/infrared integration, propulsion control, fleet
management and AI incident assistance are not implemented features.

## Technologies used

QNX OS / SDP 8.0; q++ GCC 12.2; mkifs/custom boot buildfile; QEMU 11.0.0 TCG;
C++17; Python 3 / sqlite3; JavaScript, HTML, CSS and SVG; Windows Job Objects;
Git; unittest; Node.js test harness; optional Zig/CMake host build tools.

## Proposed competition category

**Automotive & Mobility** — proposed because the application concerns vessel
operation and operator safety in a mobility setting. This is our category-fit
interpretation, not organizer confirmation. Select exactly one category after
owner review. Do not claim Open-Source Contribution & Ports: this is not a port
of an identified upstream project. No optional bonus prize is selected yet.

## Official requirements and dates

Checked against the [official rules](https://qnx.devpost.com/rules) and
[event page](https://qnx.devpost.com/) on 30 November 2026:

- Submission closes **15 December 2026, 14:00 EST** = **16 December, 02:00 WIB**.
  Internal deadline remains **13 December**.
- Provide one category, English materials, build/run instructions and verifiable
  QNX 8.0 use. QEMU and meaningful POSIX-based target applications are eligible.
- Supply a public source repository with an open-source license and a publicly
  visible YouTube demonstration under three minutes showing the working target.
- Keep the project available without charge/restriction for judging through
  **29 January 2027, 17:00 EST**. Judges may rely on the submitted media.
- The owner must confirm eligibility, originality/rights and that work was
  created or significantly updated in the submission period beginning 2 November.

Preserved November 6 evidence and November 30 hardening document work during
that period; the recovery Git baseline is not a fabricated creation history.
Owner attestation is still needed for entrant eligibility and any prior work.

## Links to fill before submission

| Field | Draft value / state |
|---|---|
| Source | https://github.com/arsetkus/seaguardian — target only, publication approval pending |
| Video | PENDING MISSION 04 — public YouTube URL, not a private/unlisted assumption |
| Build/run guide | Repository docs/REPRODUCING.md after publication |
| QNX evidence | Repository docs/evidence/public/ after publication |
| Screenshots | docs/assets/dashboard-normal.jpg, dashboard-emergency.jpg, dashboard-replay.jpg |
| Website | Not required for this local source/video demonstration; no public host prepared |
| Bonus tutorial/upstream/PR | Not entered / not applicable to the proposed category |

Use [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) before entering anything
on Devpost. Owner contact details and eligibility answers belong in the owner's
account workflow, not in this public draft.
