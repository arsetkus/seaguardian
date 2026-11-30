const $ = id => document.getElementById(id);
let status = null, busy = false, paused = false, ended = false, replay = null, frames = [];
const labels = {heartbeat:['Pause heartbeat','Restore heartbeat'], gps:['Fail GPS sensor','Restore GPS sensor'], ack:['Disable output ACK','Enable output ACK'], link:['Disconnect simulator link','Restore simulator link']};
function put(id, value) { if ($(id).textContent !== String(value)) $(id).textContent = value; }
async function api(path, action) {
  const controller = new AbortController();
  const timer = setTimeout(()=>controller.abort(), 6000);
  try {
    const response = await fetch(path, {signal:controller.signal,...(action ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})} : {})});
    const value = await response.json();
    if (!response.ok) throw new Error(value.error || 'Server request failed');
    return value;
  } finally { clearTimeout(timer); }
}
function controls() {
  const connected = status?.connected, e = status?.engine;
  document.querySelectorAll('button[data-action]').forEach(button => {
    const action = button.dataset.action;
    let allowed = connected && !paused && !replay && !ended;
    if (action === 'reset') allowed = !replay;
    if (action === 'release') allowed = !ended && !replay;
    if (action === 'arm') allowed &&= e?.state === 'STARTUP' && e.presence_ok && e.sensor_ok && e.speed <= .5 && status.simulator.link;
    if (action === 'recover') allowed &&= e?.state === 'SAFE_STATE' && e.presence_ok && e.sensor_ok && e.speed <= .5 && status.simulator.link;
    if (action === 'cruise') allowed &&= e?.state === 'NORMAL';
    if (action === 'sos') allowed &&= status?.simulator.link;
    button.disabled = busy || !allowed;
  });
  $('monitor').disabled = ended || !!replay || busy;
  $('export').disabled = busy || (!status?.run_id && !replay);
  $('recordings').disabled = busy;
}
function render(e, history, connected = true) {
  if (!e) return;
  put('state', connected ? e.state : 'OFFLINE');
  $('state').className = `state ${e.emergency ? 'alert' : e.state !== 'NORMAL' ? 'warning' : ''}`;
  put('reason', connected ? e.reason.replaceAll('_',' ') : 'Last snapshot retained; current safety state unknown');
  put('speed', e.speed.toFixed(1)); put('latitude', e.lat.toFixed(5)); put('longitude', e.lon.toFixed(5));
  put('presence', !connected ? 'UNKNOWN' : e.presence_ok ? 'PRESENT' : 'DELAYED / ABSENT');
  put('sensor', !connected ? 'UNKNOWN' : e.sensor_ok ? 'HEALTHY' : 'FAULT / STALE');
  put('output', connected ? e.output : 'UNKNOWN'); put('rejected', e.rejected);
  put('position-label', e.sensor_ok && connected ? 'SIMULATED POSITION' : 'LAST KNOWN / UNTRUSTED');
  put('updated', new Date(e.received_at).toLocaleTimeString());
  put('runtime', `Controller uptime ${(e.uptime_ms/1000).toFixed(0)} s · ${e.target_platform}`);
  put('target-label', e.target_platform?.startsWith('QNX ') ? 'QNX 8 / QEMU' : 'HOST REFERENCE');
  put('target-badge', e.target_platform?.startsWith('QNX ') ? 'QNX ENGINE · SIMULATED VESSEL' : 'HOST ENGINE · SIMULATED VESSEL');
  const guidance = {STARTUP:'Inputs healthy? Arm the simulation to begin.', NORMAL:'Cruise or inject a fault. Safety decisions run in the controller.',
    WARNING:'Heartbeat delayed. Restore it before 6 s to avoid escalation.', SENSOR_FAULT:'Restore GPS updates. Heartbeat timeout detection remains active.',
    EMERGENCY:'Simulated safety output requested. Wait for the vessel to stop and output ACK.',
    SAFE_STATE:'Restore heartbeat, GPS and simulator link. Then request recovery while stationary.', RECOVERY:'The controller is checking healthy conditions for 1 s.'};
  put('next-step', guidance[e.state] || 'Inspect the event timeline.');
  $('events').replaceChildren(...[...history].reverse().map(event => {
    const li = document.createElement('li'), time = document.createElement('time'), strong = document.createElement('strong');
    time.textContent = `${new Date(event.received_at).toLocaleTimeString()} · +${event.uptime_ms} ms`;
    strong.textContent = event.state;
    li.append(time,strong,document.createTextNode(` / ${event.reason.replaceAll('_',' ')}${event.cause === 'event_rejected' ? ' · REQUEST REJECTED' : ''}`));
    return li;
  }));
}
function notice(message) { $('view-notice').hidden = !message; put('view-notice', message || ''); }
function invalidateLive(message) {
  if (status) status.connected = false;
  put('connection','DASHBOARD DISCONNECTED · DATA STALE'); $('connection').className='connection';
  put('state','UNKNOWN'); $('state').className='state warning';
  put('reason','Current controller health and safety output cannot be confirmed');
  for (const id of ['presence','sensor','output']) put(id,'UNKNOWN');
  for (const id of ['speed','latitude','longitude','rejected']) put(id,'—');
  put('position-label','NO CURRENT POSITION'); put('updated','STALE');
  put('runtime','Controller link unavailable; previous timeline is historical');
  put('next-step','Restore the connection or start a new simulation. A stopped VM cannot perform safety actions.');
  put('feedback',message);
}
async function refresh() {
  if (ended || replay || paused) { controls(); return; }
  try {
    const next = await api('/api/status');
    if (replay || paused || ended) return;
    status = next;
    const connected = status.connected;
    put('connection', connected ? 'CONNECTED / CONTROLLER CONFIRMED' : status.error || status.engine ? 'ENGINE DISCONNECTED · DATA STALE' : 'BOOTING CONTROLLER…');
    $('connection').className = `connection ${connected ? 'online' : ''}`;
    put('session-label', `Isolated ${status.mode.toUpperCase()} session / ${status.run_id.slice(0,8)}`);
    if (status.engine) render(status.engine, status.history, connected);
    else {
      put('state',status.error ? 'OFFLINE' : 'BOOTING');
      put('reason', status.error || 'Waiting for fresh QNX controller output');
      for (const id of ['speed','latitude','longitude','rejected']) put(id,'—');
      for (const id of ['presence','sensor','output']) put(id,'UNKNOWN');
      put('target-label','BOOTING'); put('position-label','NO CURRENT POSITION');
      put('target-badge',`${status.mode.toUpperCase()} TARGET BOOTING`);
      put('runtime','Waiting for current controller data');
      $('events').replaceChildren(Object.assign(document.createElement('li'),{textContent:'Waiting for current controller events.'}));
    }
    for (const [id,key] of [['heartbeat','heartbeat'],['gps','gps'],['ack','auto_ack'],['link','link']]) {
      const enabled = id === 'gps' ? status.simulator.gps === 'healthy' : status.simulator[key];
      put(id, labels[id][enabled ? 0 : 1]);
      $(id).dataset.action = `${id === 'ack' ? 'ack' : key}_${enabled ? 'off' : 'on'}`;
    }
    if (status.error) put('feedback', status.error + '. Start a new simulation to restart the controller.');
    if (!connected && status.engine) invalidateLive(status.adapter_stop_reason ? `Adapter stopped: ${status.adapter_stop_reason}.` : 'Controller output is stale or disconnected.');
  } catch (error) {
    if (replay || paused || ended) return;
    invalidateLive(error.name === 'AbortError' ? 'Controller request timed out.' : error.message);
  }
  controls();
}
document.querySelectorAll('button[data-action]').forEach(button => button.addEventListener('click', async () => {
  if (busy) return;
  const action = button.dataset.action;
  busy = true; controls(); put('feedback','Waiting for confirmation…');
  try {
    const result = await api('/api/command', action);
    if (action === 'release') {
      ended = true; notice('Session ended. Its recording remains available in this browser. Start a new simulation to continue.');
      put('state','SESSION ENDED'); put('connection','CONTROLLER STOPPED');
    } else if (action === 'reset') {
      ended = false; paused = false; status = result; notice(''); put('monitor','Pause monitoring');
    }
    put('feedback', result.accepted_sequence ? `Controller accepted #${result.accepted_sequence}: ${result.state.replaceAll('_',' ')}.` : action === 'release' ? 'Session ended and recording preserved.' : action === 'reset' ? 'New controller is booting. Previous recording preserved.' : 'Simulator setting updated. Controller state will follow its own rules.');
  } catch (error) { put('feedback', error.message); }
  finally { busy = false; await refresh(); controls(); }
}));
$('monitor').addEventListener('click', () => {
  paused = !paused; put('monitor',paused ? 'Resume monitoring' : 'Pause monitoring');
  notice(paused ? 'MONITORING PAUSED · The controller and simulator continue. Displayed values are a frozen snapshot.' : '');
  if (paused) put('connection','MONITORING PAUSED'); else refresh();
  controls();
});
async function loadRecording() {
  try {
    replay = await api(`/api/replay?run=${encodeURIComponent($('recording').value)}`);
    frames = replay.records;
    $('frame').max = Math.max(0, frames.length - 1); $('frame').value = frames.length - 1;
    drawFrame(); controls();
  } catch (error) { put('feedback',error.message); }
}
function drawFrame() {
  const index = Number($('frame').value), e = frames[index];
  if (!e) { notice('This recording contains no controller snapshots yet.'); return; }
  const history = frames.slice(0,index+1).filter((frame,i,all) => !i || frame.state !== all[i-1].state || frame.cause === 'event_rejected').slice(-200);
  render(e,history); put('connection','RECORDED SNAPSHOT / READ ONLY');
  put('frame-time',`${new Date(e.received_at).toLocaleTimeString()} · ${index+1}/${frames.length}`);
  notice('REPLAY MODE · Values below are recorded. The active controller continues independently.');
}
$('recordings').addEventListener('click', async () => {
  try {
    const data = await api('/api/history');
    $('recording').replaceChildren(...data.runs.map(run => {
      const option=document.createElement('option'); option.value=run.id;
      option.textContent=`${new Date(run.created_at).toLocaleString()} / ${run.target.toUpperCase()} / ${run.closed_at ? 'Archived' : 'Active'} / ${run.id.slice(0,8)}`;
      return option;
    }));
    if (!data.runs.length) throw new Error('No recordings yet. Start a simulation first.');
    $('replay-panel').hidden=false; await loadRecording();
  } catch (error) { put('feedback',error.message); }
});
$('recording').addEventListener('change',loadRecording);
$('frame').addEventListener('input',drawFrame);
$('live').addEventListener('click', () => { replay=null; frames=[]; paused=false; $('replay-panel').hidden=true; notice(ended ? 'Session ended. Start a new simulation to continue.' : ''); put('monitor','Pause monitoring'); if (ended) { put('state','SESSION ENDED'); put('connection','CONTROLLER STOPPED'); } refresh(); });
$('export').addEventListener('click', async () => {
  try {
    const recording = await api(`/api/export?run=${encodeURIComponent(replay?.run_id || status.run_id)}`);
    const url=URL.createObjectURL(new Blob([JSON.stringify(recording,null,2)],{type:'application/json'}));
    const anchor=document.createElement('a'); anchor.href=url; anchor.download=`seaguardian-${recording.run_id.slice(0,8)}.json`;
    anchor.click(); setTimeout(()=>URL.revokeObjectURL(url),1000); put('feedback','Recording exported.');
  } catch (error) { put('feedback',error.message); }
});
async function poll() { await refresh(); setTimeout(poll,500); }
controls(); poll();
