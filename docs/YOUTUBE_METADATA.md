# YouTube publication preparation

Draft metadata only. No video has been uploaded. Public upload requires separate
Project Owner approval after the final media review.

## Proposed title

**SeaGuardian | QNX 8.0 Marine Safety Prototype — When Every Second Matters**

## Proposed description

SeaGuardian demonstrates a C++ safety engine actually running on QNX 8.0 inside
QEMU, with a local vessel simulator, dashboard and incident replay.

The guest handles heartbeat deadlines, telemetry validation, manual SOS,
emergency latching and guarded recovery. This demonstration shows simulated
normal operation, a persistent emergency during invalid GPS, acknowledgment and
recovery, heartbeat warning/escalation and read-only incident replay.

ALL vessel motion, presence/sensor inputs and control outputs are simulated.
This is a research/hackathon prototype, not certified maritime safety equipment.
There is no physical wearable integration, real vessel engine control, deployed
marine system or guaranteed accident prevention. A stopped VM cannot act.

Mission 02 measurements: 20 warm sequential trials on a QNX 8.0 x86_64 guest,
QEMU 11.0.0 TCG, 2 vCPU, 512 MiB. Configured threshold 6,000 ms; observed
minimum 6,000, median 6,010, p95 6,018 (nearest rank), maximum 6,019 ms.
Timing uses guest monotonic heartbeat receipt to emergency, not host/browser/
physical-actuator latency or a guaranteed worst-case bound.

Source repository: [INSERT APPROVED PUBLIC REPOSITORY URL AFTER PUBLICATION]
Intended destination: https://github.com/arsetkus/seaguardian
Build and run guide: docs/REPRODUCING.md in the approved source release.

00:00 The maritime safety problem
00:15 Introducing SeaGuardian
00:35 Why QNX matters
00:55 Actual QNX-backed software demonstration
01:55 Target execution evidence
02:05 Measured QNX/QEMU results
02:25 Future work and closing

English narration uses the locally generated Kokoro Michael voice (am_michael).
The initial Windows Zira voice was replaced after owner feedback. No external voice API, stock footage, music or voice cloning
was used. Dashboard footage is actual software capture. Title cards, diagrams
and the benchmark plot are editorial graphics. The console view shows selected
genuine QNX serial output; it is labeled as a captured evidence viewer rather
than a live/native terminal screenshot.

Copyright © 2026 Arset Kusnadi. Project-owned source: MIT. Third-party tools and
QNX components retain their own terms. No sponsorship/endorsement is asserted;
ARKUS is not represented as an incorporated company.

#QNX #SeaGuardian #Hackathon #EmbeddedSystems

## Prepared media and upload checks

- Master: `media/submission/seaguardian-michael-1080p.mp4`.
- English sidecar: `media/submission/subtitles/seaguardian-en.srt`; subtitles are
  also burned into the master. Do not enable an overlapping second display.
- Thumbnail: `media/submission/youtube-thumbnail.png`, 1280×720, original artwork.
- Cover: `media/submission/devpost-cover.png`, 1600×900, original artwork.
- Review the complete video with sound on a normal display and headphones.
- Confirm pronunciations and number readout; synthetic voice may be replaced
  with the owner's recording if preferred. Re-render/recheck timing after edits.
- Verify title/thumbnail remain truthful and do not imply physical deployment.
- Recheck YouTube/Devpost requirements at publication; file dimensions here are
  production choices, not a claim of a current platform upload limit.
- Obtain approval for the exact master hash, thumbnail, text and public upload.
- After approval/upload, check signed-out visibility and the final URL; then
  update DEVPOST_SUBMISSION.md. Do not upload a raw take or private production log.
