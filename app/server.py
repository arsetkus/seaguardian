"""Local demo server: isolated QNX sessions, simulator, and durable replay."""
import argparse
from collections import deque
from contextlib import contextmanager
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import threading
import time
from urllib.parse import urlparse, parse_qs
from store import Store, utc_now

ROOT = Path(__file__).resolve().parents[1]


class Simulator:
    def __init__(self, command, *, store=None, run_id=None, mode='host'):
        self.lock = threading.RLock()
        self.changed = threading.Condition(self.lock)
        self.token = secrets.token_hex(24)
        self.run_id = run_id or secrets.token_hex(16)
        self.store, self.mode = store, mode
        self.seq, self.snapshot = 0, None
        self.history = deque(maxlen=200)
        self.results = {}
        self.hb, self.gps, self.auto_ack, self.link = True, 'healthy', True, True
        self.speed, self.heading = 0.0, 35.0
        self.lat, self.lon = -8.65, 115.22
        self.error = None
        self.stop = threading.Event()
        log_dir = ROOT / 'logs' / self.run_id
        self.log_dir = log_dir
        log_dir.mkdir(parents=True, exist_ok=True)
        self.stderr = (log_dir / 'bridge-errors.log').open('w', encoding='utf-8')
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=self.stderr, text=True, bufsize=1,
                env={**os.environ, 'SEAGUARDIAN_TOKEN': self.token}, cwd=ROOT)
        except Exception:
            self.stderr.close()
            raise
        self.reader_thread = threading.Thread(target=self.read, daemon=True)
        self.simulator_thread = threading.Thread(target=self.run, daemon=True)
        self.reader_thread.start()
        self.simulator_thread.start()

    def send(self, command):
        with self.lock:
            self.seq += 1
            self.process.stdin.write(f'1 {self.seq} {command}\n')
            self.process.stdin.flush()
            return self.seq

    def read(self):
        try:
            for line in self.process.stdout:
                value = json.loads(line)
                with self.changed:
                    old = self.snapshot
                    value['received_at'] = utc_now()
                    value['received_monotonic'] = time.monotonic()
                    value['heading'] = self.heading
                    value.setdefault('target_platform', 'Host C++ reference engine')
                    self.snapshot = value
                    if self.store:
                        self.store.record(self.run_id, {k: v for k, v in value.items() if k != 'received_monotonic'})
                    if old is None or old['state'] != value['state'] or value['cause'] == 'event_rejected':
                        self.history.append(value.copy())
                    if value['cause'] in ('event_accepted', 'event_rejected'):
                        self.results[value.get('event_sequence', value['sequence'])] = value.copy()
                        while len(self.results) > 64: del self.results[next(iter(self.results))]
                    self.changed.notify_all()
        except (ValueError, OSError) as exc:
            self.error = str(exc)
        finally:
            with self.changed:
                self.error = self.error or 'Safety engine disconnected'
                self.changed.notify_all()

    def telemetry(self):
        if self.gps == 'healthy': return self.send(f'TEL {self.speed:.2f} {self.lat:.7f} {self.lon:.7f} 0')
        if self.gps == 'fault': return self.send('FAULT')
        if self.gps == 'invalid': return self.send('TEL 0 999 999 0')

    def run(self):
        try:
            while not self.stop.is_set():
                with self.lock:
                    if self.snapshot and self.snapshot['emergency']:
                        self.speed = max(0, self.speed - 2)
                        if self.link and self.auto_ack and self.speed == 0 and self.snapshot['state'] == 'EMERGENCY': self.send('ACK')
                    distance = self.speed * 0.514444 * 0.5
                    self.lat += distance * math.cos(math.radians(self.heading)) / 111320
                    self.lon += distance * math.sin(math.radians(self.heading)) / (111320 * math.cos(math.radians(self.lat)))
                    if self.link:
                        if self.hb: self.send('HB 0')
                        self.telemetry()
                self.stop.wait(0.5)
        except (BrokenPipeError, OSError, ValueError) as exc: self.error = str(exc)

    def command(self, action):
        with self.changed:
            if not self.connected(): raise ValueError('Safety engine is booting, stale, or unavailable')
            if action == 'heartbeat_off': self.hb = False
            elif action == 'heartbeat_on': self.hb = True
            elif action == 'gps_off': self.gps = 'fault'
            elif action == 'gps_on': self.gps = 'healthy'
            elif action == 'gps_stale': self.gps = 'silent'
            elif action == 'gps_invalid': self.gps = 'invalid'
            elif action == 'ack_off': self.auto_ack = False
            elif action == 'ack_on': self.auto_ack = True
            elif action == 'link_off': self.link = False
            elif action == 'link_on': self.link = True
            elif action == 'cruise':
                if self.snapshot['state'] != 'NORMAL': raise ValueError('Reach NORMAL before cruising')
                self.speed = 12
            elif action == 'stop': self.speed = 0
            elif action in ('arm', 'recover', 'sos'):
                if not self.link: raise ValueError('Restore the simulator link before sending a request')
                command = {'arm': f'ARM {self.token}', 'recover': f'RECOVER {self.token}', 'sos': 'SOS'}[action]
                seq = self.send(command)
                deadline = time.monotonic() + 4
                while seq not in self.results and not self.error and time.monotonic() < deadline:
                    self.changed.wait(timeout=max(0.01, deadline - time.monotonic()))
                result = self.results.get(seq)
                if result is None: raise ValueError('Controller confirmation timed out; inspect current state before retrying')
                if result['cause'] != 'event_accepted':
                    raise ValueError(f"Controller rejected {action} in {result['state']}. Check fresh inputs, stationary speed and confirmed output before recovery.")
                return {'accepted_sequence': seq, 'state': result['state'], 'reason': result['reason']}
            else: raise ValueError('Unknown simulation action')
            return {'simulation_updated': action}

    def connected(self):
        return bool(self.snapshot and not self.error and self.process.poll() is None
                    and time.monotonic() - self.snapshot['received_monotonic'] < 3)

    def status(self):
        with self.lock:
            adapter = {}
            if self.mode == 'qnx':
                try: adapter = json.loads((self.log_dir/'adapter-status.json').read_text())
                except (OSError, ValueError): pass
            return {'run_id': self.run_id, 'mode': self.mode, 'engine': self.snapshot,
                    'history': list(self.history), 'connected': self.connected(), 'error': self.error,
                    'transport_status': 'connected' if self.connected() else 'disconnected' if self.snapshot or self.error else 'booting',
                    'adapter_stop_reason': adapter.get('stop_reason'),
                    'simulator': {'heartbeat': self.hb, 'gps': self.gps, 'auto_ack': self.auto_ack, 'link': self.link}}

    def close(self):
        self.stop.set()
        self.simulator_thread.join(timeout=2)
        try:
            if not self.process.stdin.closed: self.process.stdin.close()
            self.process.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.process.terminate()
            self.process.wait(timeout=5)
        self.reader_thread.join(timeout=3)
        self.process.stdout.close()
        self.stderr.close()
        if self.store: self.store.finish(self.run_id)


class SessionPool:
    def __init__(self, mode='qnx', max_sessions=3, database=None, idle_seconds=900):
        self.mode, self.max_sessions, self.idle_seconds = mode, max_sessions, idle_seconds
        self.lock = threading.RLock()
        self.sessions, self.access = {}, {}
        self.store = Store(database or ROOT / 'logs/demo.sqlite3')
        self.stop = threading.Event()
        self.reaper = threading.Thread(target=self.reap, daemon=True)
        self.reaper.start()

    def create(self, owner):
        if len(self.sessions) >= self.max_sessions: raise RuntimeError('All demo slots are busy. Close an existing session or try again later.')
        run_id = secrets.token_hex(16)
        directory = ROOT / 'logs' / run_id
        directory.mkdir(parents=True, exist_ok=True)
        if self.mode == 'qnx': command = [sys.executable, str(ROOT / 'app/qnx_adapter.py'), '--log-dir', str(directory)]
        else: command = [str(ROOT / 'build' / ('seaguardian.exe' if os.name == 'nt' else 'seaguardian')), str(directory / 'engine.jsonl')]
        self.store.create(run_id, owner, self.mode)
        try: simulation = Simulator(command, store=self.store, run_id=run_id, mode=self.mode)
        except Exception:
            self.store.finish(run_id)
            raise
        self.sessions[owner] = simulation
        return simulation

    @contextmanager
    def use(self, owner):
        with self.lock:
            simulation = self.sessions.get(owner) or self.create(owner)
            self.access[owner] = time.monotonic()
            yield simulation

    def reset(self, owner):
        with self.lock:
            previous = self.sessions.pop(owner, None)
            if previous: previous.close()
            simulation = self.create(owner)
            self.access[owner] = time.monotonic()
            return simulation.status()

    def release(self, owner):
        with self.lock:
            previous = self.sessions.pop(owner, None)
            self.access.pop(owner, None)
            if previous: previous.close()

    def reap(self):
        while not self.stop.wait(15):
            with self.lock:
                for owner in [owner for owner, touched in self.access.items() if time.monotonic() - touched > self.idle_seconds]: self.release(owner)

    def close(self):
        self.stop.set()
        self.reaper.join(timeout=2)
        with self.lock:
            for owner in list(self.sessions): self.release(owner)
            self.store.close()


def make_handler(source):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass

        def reply(self, status, data, content_type='application/json', download=False):
            payload = json.dumps(data).encode() if content_type == 'application/json' else data
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(payload)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'")
            if download: self.send_header('Content-Disposition', 'attachment; filename="seaguardian-recording.json"')
            if getattr(self, 'new_owner', False): self.send_header('Set-Cookie', f'sg_owner={self.owner}; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400')
            self.end_headers()
            try: self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError): pass

        def allowed(self):
            expected = f'127.0.0.1:{self.server.server_port}'
            return self.headers.get('Host') == expected and self.headers.get('Origin', f'http://{expected}') == f'http://{expected}'

        def identify(self):
            cookie = SimpleCookie()
            try: cookie.load(self.headers.get('Cookie', ''))
            except Exception: pass
            owner = cookie.get('sg_owner')
            owner = owner.value if owner else ''
            self.new_owner = not bool(re.fullmatch('[a-f0-9]{48}', owner))
            self.owner = secrets.token_hex(24) if self.new_owner else owner

        @contextmanager
        def simulation(self):
            if isinstance(source, SessionPool):
                with source.use(self.owner) as value: yield value
            else: yield source

        def do_GET(self):
            if not self.allowed(): return self.reply(403, {'error': 'Use the localhost URL printed by the server'})
            self.identify()
            url = urlparse(self.path)
            try:
                if url.path == '/api/status':
                    with self.simulation() as simulation: return self.reply(200, simulation.status())
                if url.path == '/api/history' and isinstance(source, SessionPool): return self.reply(200, {'runs': source.store.history(self.owner)})
                if url.path in ('/api/export', '/api/replay') and isinstance(source, SessionPool):
                    run = parse_qs(url.query).get('run', [''])[0]
                    if not run:
                        with self.simulation() as simulation: run = simulation.run_id
                    return self.reply(200, source.store.export(self.owner, run), download=url.path == '/api/export')
                assets = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css')}
                if url.path not in assets: return self.reply(404, {'error': 'Not found'})
                name, mime = assets[url.path]
                self.reply(200, (ROOT / 'app/web' / name).read_bytes(), mime)
            except ValueError as exc: self.reply(404, {'error': str(exc)})
            except RuntimeError as exc: self.reply(503, {'error': str(exc)})
            except OSError: self.reply(503, {'error': 'Engine could not start. Check the installation and server logs.'})

        def do_POST(self):
            if not self.allowed(): return self.reply(403, {'error': 'Origin rejected'})
            self.identify()
            if self.path != '/api/command': return self.reply(404, {'error': 'Not found'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 1024 or self.headers.get('Content-Type') != 'application/json': return self.reply(400, {'error': 'Send a JSON body smaller than 1 KB'})
                self.connection.settimeout(5)
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict) or not isinstance(data.get('action'), str): raise ValueError('Missing action')
                if isinstance(source, SessionPool) and data['action'] == 'reset': return self.reply(200, source.reset(self.owner))
                if isinstance(source, SessionPool) and data['action'] == 'release':
                    source.release(self.owner)
                    return self.reply(200, {'released': True})
                with self.simulation() as simulation: self.reply(200, simulation.command(data['action']))
            except (ValueError, OSError) as exc: self.reply(400, {'error': str(exc)})
            except RuntimeError as exc: self.reply(503, {'error': str(exc)})
    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--mode', choices=('qnx', 'host'), default='qnx')
    parser.add_argument('--max-sessions', type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.max_sessions <= 8: parser.error('Choose 1 to 8 demo sessions')
    required = [ROOT / '.tools/qemu/qemu-system-x86_64.exe', ROOT / 'build/qnx-x86_64/live.ifs'] if args.mode == 'qnx' else [ROOT / 'build' / ('seaguardian.exe' if os.name == 'nt' else 'seaguardian')]
    for path in required:
        if not path.exists(): parser.error(f'Missing {path}; see README setup instructions')
    (ROOT / 'logs').mkdir(exist_ok=True)
    pool = SessionPool(args.mode, args.max_sessions)
    server = None
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(pool))
        server.daemon_threads = True
        print(f'SeaGuardian {args.mode.upper()} demo: http://127.0.0.1:{server.server_port}', flush=True)
        server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        if server: server.server_close()
        pool.close()


if __name__ == '__main__': main()
