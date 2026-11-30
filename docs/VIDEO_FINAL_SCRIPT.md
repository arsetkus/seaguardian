# SeaGuardian — final English video script

Produced locally in Mission 04 from docs/VIDEO_SCRIPT.md and the approved 2:45 narrative.

Selected master: `media/submission/seaguardian-michael-1080p.mp4`; the canonical hackathon filename is an identical alias.
1920×1080, 30 FPS, H.264/AAC, 165 seconds. English narration: **Kokoro Michael / am_michael**, generated locally at speed 1.0.
English captions are burned in and supplied as SRT. The first Windows Zira version was rejected as too mechanical and retained privately.

Michael and Adam samples were generated. Michael is the revised main voice. No text was sent to a voice service; official model files were downloaded and hash-verified.

## 00:00–00:15 — problem

Visual: `graphics/title-card.png`.

When a small-vessel operator can no longer respond, a status screen is not enough. A local controller must recognize missing signals without mistaking every sensor fault for proof of an accident.

Measured narration: 14.133 s within 15 s.

## 00:15–00:35 — introducing

Visual: `graphics/introduction.png`.

SeaGuardian explores that software problem. A local simulator supplies presence and vessel telemetry. The dashboard explains controller decisions and preserves incident history. Every sensor input, vessel movement, and control output shown here is simulated.

Measured narration: 18.893 s within 20 s.

## 00:35–00:55 — why-qnx

Visual: `graphics/architecture.png`.

The C++ safety engine executes on QNX eight point zero inside QEMU. Heartbeat deadlines, sensor validation, emergency latching, acknowledgment, and recovery guards run in the guest. Python provides the simulator and local dashboard.

Measured narration: 18.995 s within 20 s.

## 00:55–01:03 — normal

Visual: `raw/take-02/normal.webm`.

Fresh stationary inputs permit arming. The simulated vessel can then cruise in NORMAL.

Measured narration: 6.682 s within 8 s.

## 01:03–01:15 — sos-gps

Visual: `raw/take-02/sos-gps.webm`.

With acknowledgment disabled, manual SOS latches EMERGENCY. Invalid GPS telemetry cannot erase that emergency.

Measured narration: 10.150 s within 12 s.

## 01:15–01:23 — recovery

Visual: `raw/take-02/recovery.webm`.

QNX verifies healthy, stationary inputs for one second before recovery completes.

Measured narration: 7.225 s within 8 s.

## 01:23–01:38 — heartbeat

Visual: `raw/take-02/heartbeat.webm`.

Now heartbeat stops while telemetry stays fresh. The guest warns after three seconds and escalates after six. We show this wait at normal speed.

Measured narration: 10.815 s within 15 s.

## 01:38–01:55 — replay

Visual: `raw/take-02/replay.webm`.

Incident history retains the transitions. Replay is explicitly read-only and separate from the live controller. A stopped virtual machine cannot continue protecting a vessel.

Measured narration: 13.073 s within 17 s.

## 01:55–02:05 — console

Visual: `screenshots/qnx-terminal.png`.

This is actual captured QNX serial output, showing the target platform and successful guest tests.

Measured narration: 7.698 s within 10 s.

## 02:05–02:25 — benchmark

Visual: `graphics/benchmark.png`.

Twenty guest-clock trials targeted six seconds. Minimum: six thousand. Median: six thousand and ten. Ninety-fifth percentile: six thousand and eighteen. Maximum: six thousand and nineteen. Simulation measurements, not worst-case guarantees.

Measured narration: 18.771 s within 20 s.

## 02:25–02:45 — closing

Visual: `graphics/closing-card.png`.

SeaGuardian is a research prototype, not certified maritime safety equipment. Physical sensing and vessel-specific actuation remain future engineering work. Our source, tests, and reproduction guide make today's behavior reviewable. When Every Second Matters.

Measured narration: 19.594 s within 20 s.

## Technical claim validation

| Scene | Evidence and scope |
|---|---|
| problem | Problem framing; no quantified accident/prevention claim. |
| introducing | Simulator, dashboard and Mission 04 actual rehearsal. |
| why-qnx | engine/main.cpp Engine::event/tick, qnx/selftest.build/live.sh and actual QNX console. |
| normal | ARM guards, QNX HTTP suites and Mission 04 capture. |
| sos-gps | SOS/telemetry validation/emergency latching; Mission 02/03 suites and Mission 04 actual footage. |
| recovery | ACK/RECOVER/tick guards; QNX HTTP suites and real RECOVERY capture. |
| heartbeat | 3000/6000 ms guest monotonic logic; Mission 02 data and unaccelerated Mission 04 footage. |
| replay | Read-only UI, session/recording tests and lifecycle boundaries. |
| console | Genuine captured QNX identity, self-test 0, expected EOF 4, TESTS_PASSED. |
| benchmark | docs/evidence/public/mission-02-summary.json: 20 warm QNX/QEMU trials, nearest-rank p95. |
| closing | KNOWN_LIMITATIONS.md and actual source/test/reproduction guide. |

Benchmark: 20 samples; target 6000 ms; minimum 6000; median 6010; p95 6018; maximum 6019. Reused Mission 02 warm QNX/QEMU guest-clock results, not new Mission 04 trials or a worst-case guarantee.

The console frame is a clearly labeled viewer of genuine selected serial output, not a native/live terminal screenshot. Automatic native capture failed black; exact manual fallback steps are in media/submission/README.md.

Two Michael sentences were shortened to fit their original scene windows naturally; neither voice nor heartbeat playback was accelerated. No technical values or guard behavior were changed.

Title/closing cards and diagrams are editorial artwork. Actual UI footage was not replaced by generated screens. Cuts separate phases of the same synthetic guest run.

No certification, guaranteed hard real-time performance, physical wearable, real engine control, real-world deployment or guaranteed accident prevention is claimed.

Owner must watch/listen to the complete revised master before approving publication.
