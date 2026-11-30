# GitHub source and release preparation

Target: https://github.com/arsetkus/seaguardian. **Do not create/push/publish yet.**
No tag or GitHub release has been created. The original private repository and
all historical commits must remain intact.

## Proposed repository description

QNX 8.0 marine safety research prototype with a C++ safety engine, simulated
vessel inputs and outputs, and a local dashboard with incident replay.

## Proposed topics

`qnx`, `qnx-8`, `qemu`, `marine-safety`, `embedded-systems`, `cpp`, `python`,
`simulation`, `state-machine`, `hackathon`

## Proposed release

Tag: **v1.0.0-hackathon** (proposed only).

Title: **SeaGuardian v1.0.0-hackathon — QNX research prototype**

### Release notes draft

SeaGuardian is a research/hackathon software demonstration of a local marine
safety state machine running on QNX 8.0 under QEMU. All presence signals, GPS,
vessel movement and actuator responses are simulated.

Included capabilities:

- Explicit healthy/stationary arming, manual SOS and latched emergency requests.
- Heartbeat warning at 3 seconds and emergency threshold at 6 seconds.
- Telemetry validation; sensor faults do not erase a latched emergency.
- Acknowledgment and authorized one-second guarded recovery.
- A local Python dashboard/simulator, isolated browser sessions, SQLite incident
  history, read-only replay and JSON export.
- Stale-data handling, independent bounded sink queues and tested Windows QEMU
  child ownership / lifecycle cleanup.
- Source-only QNX buildfiles, English instructions, tests and sanitized evidence.

Validated runtime source: `fa829b5`. Mission 02: eight host tests, two actual
QNX HTTP suites, five QNX lifecycle tests, guest self-test/EOF scenario and DOM
regression passed. Twenty warm guest-clock trials observed timeout at 6000–6019
ms (median 6010, p95 6018). This is not a worst-case or physical-vessel bound.
Mission 03 reproduced builds/scenarios in a separate clean source workspace;
Mission 04 rehearsed and recorded actual QNX-backed behavior without core changes.

Project-owned source is MIT, copyright © 2026 Arset Kusnadi, with explicit owner
approval. QNX SDK/runtime/IFS images, compilers, QEMU/firmware, private data and
large video files are not redistributed in the source release. Reviewers must
independently obtain legal tools and build the target images locally.

Known limits: software prototype only; no certified marine safety, guaranteed
hard real-time behavior, physical wearable/sensor integration, real propulsion
control, persistent latch across restart or real-world deployment. A dead VM
cannot provide continued protection. See docs/KNOWN_LIMITATIONS.md.

### Candidate and publication procedure

Use only the reviewed Mission 04 source snapshot described in the mission report
and its SOURCE_MANIFEST.json. It has no original .git history or private build
logs. Preserve the Mission 03 candidate as a separate prior snapshot.

Before publication, the Project Owner must approve:

1. The exact source manifest and fresh public snapshot history route.
2. Public author/contact choices; do not carry the private Git email by default.
3. GitHub creation/visibility, source push, proposed tag and release text/assets.

Only after that approval: initialize a fresh repository from the candidate,
use the approved identity, inspect staged files/history, make an honest release
snapshot commit, connect the exact approved remote and publish. Do not use a
mirror push or rewrite/delete original private history. Do not copy the original
.git folder. No publication commands are executed in Mission 04.

After publishing, verify signed-out source access, MIT detection, working asset
links and the reproduction guide. Record the public release commit separately
from the original private validated runtime commit. Proposed release assets are
the source archive and sanitized documentation only; the video is published
separately after its own approval. Do not attach a QNX binary or IFS image.
