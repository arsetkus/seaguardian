# SeaGuardian — Mission 04 demonstration rehearsal

Rehearsed locally on 1 December 2026 WIB (raw evidence timestamps are UTC).
Runtime source: fa829b5; accepted preparation baseline: 8cd8558. The actual QNX
8.0 x86_64 guest ran under the existing QEMU 11.0.0 TCG configuration. The
application listened on loopback only. No core implementation was changed.

## Results

| Scenario | Observed result | Status |
|---|---|---|
| Healthy startup/arming/cruise | QNX platform confirmed; NORMAL at simulated 12 kn | PASS |
| Manual SOS with ACK disabled | EMERGENCY, output REQUESTED | PASS |
| Invalid GPS during emergency | Sensor FAULT / STALE; state remained EMERGENCY | PASS |
| GPS restored | Healthy sensors did not clear the latch | PASS |
| Safe recovery | ACK produced SAFE_STATE; fresh stationary inputs allowed RECOVERY then NORMAL | PASS |
| GPS fault outside emergency | SENSOR_FAULT; restoration returned NORMAL | PASS |
| Operator heartbeat loss | WARNING followed by EMERGENCY while telemetry stayed healthy | PASS |
| Incident history/replay | Real recorded transitions displayed; recovery control disabled in replay | PASS |
| Session cleanup | Capture/rehearsal sessions explicitly released | PASS |
| Functional guest console | QNX identity, engine self-test exit 0 and expected timer/EOF exit 4; TESTS_PASSED | PASS |

The rehearsal matched current DOM #state exactly, not historical timeline text.
Seven genuine 1920×1080 browser captures were saved: normal, warning, emergency,
recovery, replay, GPS-fault/latched-emergency and heartbeat emergency. The
application was not modified with injected state, mock responses or replacement
interfaces. Coordinates and vessel activity are synthetic simulator data.

## Recording

Two walkthrough takes were recorded. The second leaves a stable initial hold
before actions, then the edit trims the first second/loading and excess end
holds. All phases use the same synthetic guest session; ordinary cuts separate
phases. Heartbeat footage is played at normal speed, not time-compressed.
The 1-second recovery state is present in the rendered video (reviewed at
approximately 01:18.6); WARNING is visible around 01:28 and invalid GPS with a
latched emergency around 01:08. These are edit observation times, not timing
benchmarks. The guest threshold and browser display delay are different things.

Private evidence: `.recovery/mission-04/rehearsal.json`, both take reports,
private export, full serial log and render command logs. Sanitized results and
hashes are in docs/evidence/public/mission-04-summary.json and the media manifest.

## Failures and adjustments retained honestly

- Initial browser verification used a Windows drive path as an ES-module import.
  Node rejected the scheme; a proper file URL fixed it. No application failure.
- The first benchmark narration was 22.040 seconds for a 20-second scene. It was
  shortened and regenerated offline, preserving all five reported metrics and
  caveats. Selected narration now fits every scene; old cue takes remain local.
- Native-window recording returned an all-black console image; the dedicated
  console was not exposed in the desktop window inventory. That image is
  quarantined under raw/ and is not claimed as terminal evidence.
- The selected console asset is instead an explicitly labeled evidence viewer
  containing genuine QNX output. A native terminal-window screenshot remains an
  optional manual replacement; exact steps are in media/submission/README.md.

No rehearsal application assertion failed. The above tooling/production issues
do not constitute additional timing samples or hidden core fixes. The original
Mission 02/03 source history and raw evidence are preserved.

The first complete Windows Zira master was rejected by the owner as too mechanical.
Michael and Adam neural samples were then generated locally. Michael was selected
for the revised master; two sentences were shortened to fit without speeding
up narration or actual software footage. Prior voice takes remain private.

## Remaining owner review

Watch/listen to the complete master with headphones and check pronunciations,
readability on a normal screen, subtitles, cuts and public-facing wording.
Automated full decode, actual browser playback to the end at rate 1, audio-level
measurement and sampled visual checks were completed; these do not replace the
owner's perceptual approval. No public upload or submission is authorized here.
