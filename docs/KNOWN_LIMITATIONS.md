# Known limitations — Mission 02

SeaGuardian is a research and hackathon prototype, not a certified marine
safety system. All vessel, presence/wearable, GPS, actuator and ACK signals are
simulated. No physical propulsion, steering, wearable, camera or infrared
hardware has been integrated or tested.

## Failure semantics

| Condition | Implemented response | Boundary |
|---|---|---|
| HB absent, controller/serial still alive | WARNING at 3 s with fresh sensors; latched EMERGENCY at 6 s | No independent proof that a real person is absent |
| TEL invalid or stale | SENSOR_FAULT; cannot erase a latched emergency | No real GPS receiver validation |
| Simulator link toggle off | Stops simulated inputs; guest timer keeps running | Serial socket and VM remain alive; this is not a transport crash |
| Engine stdin EOF | Latch transport_eof, queue final record, drain at most 250 ms, exit 4 | No continued operation after exit; blocked sinks may lose the final record |
| Serial disconnect, stale controller output or VM death | Adapter stops, bounded child cleanup; API disconnected; live UI UNKNOWN | No actuator can be commanded by a terminated VM |
| Browser request failure/timeout | Live health and position cleared; controls disabled; request timeout 6 s | Polling and scheduling add detection delay; paused/replay views are snapshots |
| Output or audit failure/stall >1 s | runtime_fault, simulated emergency requested while process runs; ARM/ACK/RECOVER denied while fault persists | This is software fault handling, not a hardware fail-safe |
| Controller restart | Fresh unarmed STARTUP | Emergency latch is not persisted across restarts |

Two independent writer threads keep stdout/audit sink I/O outside the control
loop. Each queue holds at most 256 pending records plus one in-flight write.
Periodic records are discarded first under pressure. If all pending records
are critical, a new critical record replaces the oldest and a sticky loss fault
prevents recovery in that process. A failed sink drops subsequent records.
`record_id`, `output_dropped`, `audit_dropped`, `runtime_fault` and
`transport_connected` expose these limits. Neither disk durability (fsync) nor
lossless delivery is guaranteed. A single stalled critical record can remain
blocked in the kernel until the process exits.

The control loop uses steady_clock with a nominal 20 ms sleep. Queue mutexes,
allocation, JSON formatting, input batching, OS scheduling and VM scheduling
do not have certified execution bounds. The 1 s sink watchdog and 250 ms drain
are software deadlines observed when the main thread receives CPU time.
They are not hard real-time guarantees.

## Platform and measurement limits

Only Windows-hosted QNX 8.0 x86_64 guests under QEMU TCG are revalidated.
ARM execution, physical QNX boards and real vessels remain unverified.
Kill-on-close ownership is implemented/tested on Windows; other platforms
provide graceful cleanup only and do not guarantee child death after a forced
adapter kill. Unsupported Windows job assignment fails before starting QEMU.

Twenty timing trials use one warm guest, fresh stationary telemetry and guest
monotonic timestamps. They measure heartbeat receipt to state transition, not
wire, browser, host wall-clock or physical actuator latency. Sequential trials
and their p95 do not establish worst-case latency or independent-boot statistics.
Real anonymous-pipe backpressure is tested on the host executable; it is not
claimed as a QNX serial saturation test. Dashboard stale-state tests use the
actual JavaScript in a DOM harness; no new interactive browser inspection is
claimed in Mission 02.

## Operations and publication

The standard-library HTTP development server is localhost-only. Browser-cookie
isolation is demo access control, not production identity or fleet security.
Default capacity is three VMs; each consumes 512 MiB plus QEMU overhead.
Storage quotas, production authentication, TLS, rate limits, redundancy and
operational monitoring remain future work. SQLite/serial runtime records may
contain simulated positions, session identifiers and timestamps; keep them
private unless specifically reviewed for sharing.

MIT for project-owned source was approved by Arset Kusnadi in Mission 03.
QNX SDK/runtime components and generated IFS images are not covered and must
not be published from this workspace. The source-only review is not a complete
legal or supply-chain assessment. See THIRD_PARTY_LICENSES.md and the root LICENSE.
