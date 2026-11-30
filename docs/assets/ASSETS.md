# Submission asset provenance

## Actual dashboard captures

The three JPEG files are unedited full-page browser screenshots taken in Mission
03 from the local SeaGuardian application, QNX mode, on localhost port 8873.
The application connected to an actual QNX 8.0 guest through the existing
adapter. No replacement UI, DOM state editing, compositing or synthetic test
result was used. Browser viewport was left at its existing size; the screenshots
show the application's actual responsive layout.

| File | Actual state shown |
|---|---|
| dashboard-normal.jpg | Armed NORMAL operation at simulated 12 kn, healthy sensors/presence |
| dashboard-emergency.jpg | Manual SOS, ACK disabled, latched EMERGENCY / REQUESTED; vessel slowed to 0 |
| dashboard-replay.jpg | Read-only recorded snapshot of that emergency |

Coordinates are fictional simulator test positions, not a real person's GPS.
The displayed run prefix identifies a simulated incident, not an authentication
cookie. Captures show project UI/text only; no unrelated browser tabs/account
pages or SDK license information are included. The capture session was ended.
Arset Kusnadi approved rights to project release material during Mission 03.

## Original explanatory graphics

`architecture.svg` diagrams implemented host/guest responsibilities. It is not a
screenshot or proof of an additional feature. `heartbeat-benchmark.svg` plots
the twenty Mission 02 measured overshoot values from the public summary; no
new performance run is implied. Its vertical axis is milliseconds beyond the
configured 6000 ms threshold, not total timeout latency.

These editable SVGs use generic system fonts, geometric shapes and text; no
external icon/font/image assets were downloaded. Source and caveats are printed
on the benchmark. File hashes and dimensions are recorded in
`../evidence/public/assets-manifest.json`.

The QNX text excerpt is real captured guest output, selected and labeled as an
excerpt. If shown in the video, label it captured output, not a newly executing
terminal. Actual video footage is deferred to Mission 04.

## Mission 04 additions

`mission-04/` contains new unedited 1920×1080 browser captures of the real
QNX-backed application (NORMAL, WARNING, EMERGENCY, RECOVERY and replay), plus
original editorial thumbnail/cover artwork. They were copied from the reviewed
local production directory; no fictional UI or physical-vessel photography was
inserted. See the public Mission 04 summary and its image hashes. Earlier
Mission 03 images and their provenance are retained unchanged.
