# Demo walkthrough

Start `scripts/start-demo.ps1` and open the printed localhost URL. The header
must report **QNX ENGINE · SIMULATED VESSEL** for the real-target demonstration.
HOST REFERENCE is a separate, explicitly selected development mode.

## Normal → SOS → recovery

1. Wait for healthy sensors and operator presence. Click Arm simulation.
2. Select Cruise at 12 kn. Numeric position changes while the controller stays NORMAL.
3. Trigger simulated SOS. QNX enters EMERGENCY and requests a safety output.
4. The simulated actuator slows the vessel by 2 kn every 500 ms. When stationary,
   it sends ACK. QNX moves to SAFE_STATE.
5. Click Request recovery. The controller holds RECOVERY for at least 1 second
   with healthy, stationary inputs before NORMAL.

The action response confirms the controller decision. Disabling a button in
the UI is a convenience; the QNX controller enforces the actual state guards.

## Heartbeat loss

Pause heartbeat after arming. At 3 seconds QNX displays WARNING. At 6 seconds
it latches EMERGENCY and the simulator applies its configured response. Restore
heartbeat, wait for SAFE_STATE and healthy inputs, then request recovery.
Restoring heartbeat alone never clears a latched emergency.

## GPS and output faults

- Fail GPS sensor: immediate SENSOR_FAULT outside a latched emergency.
- Stop GPS updates: SENSOR_FAULT when the last update becomes 3 seconds old.
- Send invalid GPS: coordinates outside valid bounds are rejected and marked faulty.
- Disable output ACK before SOS: QNX remains EMERGENCY even when simulated speed
  reaches zero. Enable output ACK to confirm the output and enter SAFE_STATE.

Restore GPS sensor from its toggle before recovery. A sensor fault during an
existing emergency remains visible without replacing the latched emergency state.

## Disconnection and independence

Pause monitoring freezes only the browser view. Its notice identifies the
values as a frozen snapshot; the controller and simulator keep running.

Disconnect simulator link stops host events to QNX. Its timer loop still runs.
After six seconds the controller latches EMERGENCY. Restore the link to deliver
fresh data and the actuator ACK, then follow normal recovery.
The serial transport and controller are retained during this simulated outage;
it models lost input communications, not a crashed controller.

An actual adapter/serial failure is different: the live view shows UNKNOWN /
DISCONNECTED, clears health and current numeric position, and disables engine
actions. A request times out after six seconds. Paused/replay snapshots are
retained as historical views; return to live to check the current connection.
No action is claimed after a VM stops. Use New simulation for a fresh unarmed
controller; the old recording remains available.

Actual socket disconnect and forced VM/adapter termination are exercised by
`tests/test_lifecycle.py` with SG_TEST_MODE=qnx. They are diagnostic tests,
not additional dashboard toggles. Do not describe the simulated output as
physical engine shutdown or this prototype as certified marine safety equipment.

## Recordings, reset and separate reviewers

Review recordings opens the active or an archived run. The slider scrubs a
recorded snapshot; controls are read-only in replay, and live safety processing
continues. Return to live restores the current controller view. Export evidence
downloads the selected recording as JSON.

New simulation closes and archives the old VM and starts a fresh, unarmed one.
End session frees a demo slot while preserving its recording. Up to three
browser profiles may run concurrently by default. Incognito or another browser
profile has a distinct session; another tab in the same profile shares it.

## Troubleshooting

- BOOTING normally lasts a few seconds. If it persists, inspect that run's
  `bridge-errors.log`, `qemu-launch.log` and `qnx-console.log` in `logs/`.
- If an engine is offline, New simulation starts another controller; the old
  recording remains available. Simulator-link loss uses Restore simulator link.
- If all slots are occupied, End session in another active browser, or wait for
  its 15-minute inactivity expiry. Closing a tab does not immediately stop its VM.
- Runtime defaults to localhost only; use the exact printed `127.0.0.1` URL.
