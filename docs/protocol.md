# Controller contract v1

One ASCII line per event over stdin. Each line is `1 SEQUENCE TYPE ARGUMENTS`.
Sequence is a positive unsigned 64-bit integer, strictly increasing for the
controller process session. Only one trusted simulator writer is supported.
The engine emits JSON objects, one per line, on stdout and in its local audit log.
Diagnostics go to stderr. The server never substitutes its own safety decisions.

`sequence` is the last consumed valid-envelope sequence. `event_sequence` is
the actual sequence of the most recently attempted input (zero if unparseable).
Only snapshots with `cause=event_accepted` or `event_rejected` acknowledge a
request; periodic ticks do not. This keeps a rejected telemetry message from
being mistaken for the acknowledgement of an earlier accepted request.

| Event | Arguments | Meaning |
|---|---|---|
| HB | age_ms | Operator signal, integer age 0–1000 ms |
| TEL | speed_kn latitude longitude age_ms | Finite speed 0–80, lat −90–90, lon −180–180; age 0–1000 ms |
| SOS | none | Latch immediate emergency, including before arming |
| FAULT | none | Mark telemetry untrustworthy |
| ACK | none | Simulated actuator confirms response applied |
| ARM | development_token | Startup arming, fresh presence/sensors and speed ≤0.5 |
| RECOVER | development_token | Begin recovery after confirmed output, fresh inputs, speed ≤0.5 |

Use controller receipt time minus reported age; sender wall clocks do not drive
timeouts. A malicious sender can lie about age: this is a trusted test protocol.
No extra fields allowed. Invalid telemetry marks the sensor invalid; malformed
or stale heartbeat does not refresh presence. Well-formed, authorized envelopes
consume their sequence even if a state guard denies the requested action.

## Priority and transitions

| Condition | Result |
|---|---|
| Boot | STARTUP, explicit arming required |
| SOS in any state | EMERGENCY, output REQUESTED; reset previous ACK |
| Presence absent ≥6000 ms after arming | EMERGENCY, output REQUESTED |
| EMERGENCY + ACK | SAFE_STATE, output CONFIRMED |
| Sensor invalid/stale during EMERGENCY/SAFE_STATE | Keep emergency latched; show sensor fault separately |
| SAFE_STATE + valid RECOVER | RECOVERY, keep emergency latched |
| Recovery checks lost | EMERGENCY, require a new ACK |
| Recovery checks healthy for 1000 ms | NORMAL, release emergency latch |
| Outside startup/emergency: telemetry invalid or age ≥3000 ms | SENSOR_FAULT |
| Outside startup/emergency: presence age ≥3000 ms | WARNING |
| Outside startup/emergency: fresh valid inputs | NORMAL |

Heartbeat escalation takes priority over telemetry faults. A simultaneous sensor
fault and heartbeat delay is displayed as SENSOR_FAULT until heartbeat escalation;
presence health remains independently visible. Fresh heartbeat may clear WARNING
but never clears a latched emergency. ACK is accepted only in EMERGENCY.

The timer loop ticks about every 20 ms, emitting status at least every 250 ms
under normal host I/O conditions. It records every event result and every state
change. This is a scheduling target for the prototype, not a hard deadline.
