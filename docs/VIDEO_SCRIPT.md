# Guided demonstration and English video script

Preparation only. Recording, editing and publication belong to Mission 04.
Target running time: **2:45**, with a 2:55 delivery ceiling and no material
beyond three minutes. Use actual application footage, not reconstructed states.

## Rehearsal: reliable guided sequence

1. Build images, run guest self-test, launch on localhost. Open one fresh session.
   Confirm QNX ENGINE, fresh presence/GPS, STARTUP and speed 0.
2. Arm simulation; wait for NORMAL. Cruise at 12 kn.
3. Disable output ACK **before** triggering SOS. Wait for EMERGENCY/REQUESTED.
   Watch simulated speed decrease to zero; the emergency must remain latched.
4. Optionally send invalid GPS while EMERGENCY is held: sensor becomes faulty
   without replacing the emergency. Restore GPS before recovery.
5. Enable ACK; wait for SAFE_STATE, healthy presence/sensors and stationary speed.
   Request recovery. Observe RECOVERY for at least 1 s, then NORMAL.
6. Disable ACK again; pause heartbeat while GPS stays fresh. Observe WARNING at
   about 3 s and EMERGENCY at about 6 s from the last guest heartbeat. Leave the
   warning-to-emergency wait at normal playback speed in the final video.
7. Open Review recordings; show the read-only notice and scrub the timeline.
   Replay does not change the live controller. Return to live when finished.
8. End session. Confirm CONTROLLER STOPPED; stop the launcher with Ctrl+C.

For a separate longer rehearsal, disconnect simulator link after healthy
recovery: this stops inputs but keeps the VM/serial alive. Actual serial/VM
failure is demonstrated by the lifecycle test suite, not that UI toggle.
Do not add destructive process-kill actions to the short video unless isolated
and rehearsed; never target unrelated user processes.

## Timed English narration and shot list

| Time | Actual shot | Narration |
|---|---|---|
| 0:00–0:12 | Normal dashboard, project title as an editorial caption | “SeaGuardian: When Every Second Matters. If a boat operator can no longer respond, a dashboard is not enough. We built a local safety-controller prototype on QNX 8.0.” |
| 0:12–0:28 | architecture.svg; briefly point to engine/main.cpp and custom buildfile | “The C++ safety engine runs inside QNX under QEMU. Python simulates the vessel and records events. The browser monitors state. Heartbeat deadlines, emergency latching and recovery guards execute in the guest.” |
| 0:28–0:45 | Fresh STARTUP → Arm → NORMAL → Cruise at 12 kn; QNX badge visible | “We start unarmed. Fresh presence and valid stationary telemetry are required before arming. These inputs, motion and outputs are simulated. Once armed, the vessel enters normal operation.” |
| 0:45–1:10 | Disable ACK → SOS → EMERGENCY; watch speed reach 0; optionally invalid GPS | “Now we disable acknowledgment and trigger SOS. QNX latches an emergency and requests a simulated safety output. The simulator slows the vessel, but reaching zero speed does not clear the incident. Invalid telemetry cannot erase that emergency.” |
| 1:10–1:31 | Restore GPS, enable ACK → SAFE_STATE → recovery → NORMAL | “After acknowledgment, recovery still needs healthy inputs, stationary speed and authorization. QNX holds a one-second verification window before returning to normal. Reconnecting a signal alone never clears the latch.” |
| 1:31–1:54 | Disable ACK; Pause heartbeat; show real WARNING → EMERGENCY wait | “Now the operator heartbeat stops while telemetry continues. The guest warns after three seconds and requests an emergency after six. These transitions come from the controller's own timer, independently of dashboard requests.” |
| 1:54–2:14 | Incident timeline → Review recordings; scrub one frame, read-only notice | “The timeline preserves the incident. Replay is a recorded, read-only view while the active controller remains separate. If the actual controller or transport fails, live status becomes unknown. A dead VM cannot keep protecting a vessel.” |
| 2:14–2:31 | Actual QNX console excerpt, then heartbeat-benchmark.svg | “Our controller was built and run on QNX 8.0. Twenty warm guest-clock trials observed the six-second timeout within zero to nineteen milliseconds beyond its threshold. These results are simulation measurements, not worst-case guarantees.” |
| 2:31–2:45 | Normal screenshot/title and closing limitations caption | “SeaGuardian is a research prototype, not certified marine safety equipment. Physical sensing and vessel-specific actuation remain future engineering work. Our source, tests and reproduction guide make today's behavior reviewable.” |

Read the script aloud during Mission 04; timing is a plan, not a measured audio
duration. Shorten narration rather than accelerating the real heartbeat wait.

## Prepared assets

- `docs/assets/dashboard-normal.jpg`: actual NORMAL/12 kn QNX dashboard capture.
- `docs/assets/dashboard-emergency.jpg`: actual EMERGENCY with ACK disabled.
- `docs/assets/dashboard-replay.jpg`: actual read-only replay of that incident.
- `docs/assets/architecture.svg`: diagram of implemented components, not a UI screenshot.
- `docs/assets/heartbeat-benchmark.svg`: plotted Mission 02 data, not a new benchmark.
- `docs/evidence/public/qnx-console-excerpt.txt`: selected actual guest output;
  show it as a captured console excerpt, not a live terminal session.
- `docs/evidence/public/mission-02-summary.json`: timing method and per-trial values.

## Recording and publication checklist

- [ ] Run the sequence once without recording; verify source/version and fresh VM.
- [ ] Use a readable desktop browser window; exclude account pages, unrelated tabs,
  email addresses, license keys, private paths, notifications and desktop clutter.
- [ ] Keep the QNX platform badge, state, output and simulation disclaimer legible.
- [ ] Record actual actions/state transitions; no DOM editing, mockups or false overlays.
- [ ] Caption edits/time cuts honestly; do not imply QNX runs after VM termination.
- [ ] Keep narration in English; add readable English subtitles if needed.
- [ ] Use no third-party music or logo artwork without permission.
- [ ] Check screenshot/diagram rights and public-source candidate against the inventory.
- [ ] Export and watch the entire video; verify duration below 3:00 and audio clarity.
- [ ] Owner approves final video, public YouTube upload and repository publication separately.
- [ ] Verify the uploaded video is publicly visible signed out; insert its URL into the draft.
- [ ] End sessions and stop only the demo's own server/VMs after recording.
