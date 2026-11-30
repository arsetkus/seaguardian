"""Real-process tests: no Python reimplementation of safety logic."""
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from server import Simulator, make_handler
from http.server import ThreadingHTTPServer

EXE = str(ROOT / 'build' / ('seaguardian.exe' if os.name == 'nt' else 'seaguardian'))


class ProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'build')
        self.log = Path(self.temp.name) / 'audit.jsonl'
        self.process = subprocess.Popen([EXE, str(self.log)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, env={**os.environ, 'SEAGUARDIAN_TOKEN': 'test'})
        self.events = queue.Queue()
        def read():
            for line in self.process.stdout: self.events.put(json.loads(line))
        self.reader = threading.Thread(target=read)
        self.reader.start()
        self.seq = 0
        self.wait(lambda e: e['state'] == 'STARTUP')

    def tearDown(self):
        self.process.stdin.close()
        self.process.wait(timeout=5)
        self.reader.join(timeout=1)
        self.process.stdout.close()
        self.temp.cleanup()

    def wait(self, predicate, timeout=3):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            event = self.events.get(timeout=max(0.01, until - time.monotonic()))
            if predicate(event): return event
        self.fail('Expected controller output not received')

    def send(self, command):
        self.seq += 1
        self.process.stdin.write(f'1 {self.seq} {command}\n')
        self.process.stdin.flush()
        return self.wait(lambda e: e['cause'].startswith('event_') and
                         (e['sequence'] == self.seq or e['cause'] == 'event_rejected'))

    def arm(self):
        self.send('HB 0'); self.send('TEL 0 -8 115 0')
        self.assertEqual(self.send('ARM test')['state'], 'NORMAL')

    def test_emergency_ack_fault_recovery(self):
        self.arm()
        event = self.send('SOS')
        self.assertEqual(event['state'], 'EMERGENCY')
        self.assertEqual(event['output'], 'REQUESTED')
        self.assertEqual(self.send('FAULT')['state'], 'EMERGENCY')
        self.assertEqual(self.send('ACK')['state'], 'SAFE_STATE')
        self.assertEqual(self.send('RECOVER wrong')['cause'], 'event_rejected')
        self.send('HB 0'); self.send('TEL 0 -8 115 0')
        self.assertEqual(self.send('RECOVER test')['state'], 'RECOVERY')
        result = self.wait(lambda e: e['state'] == 'NORMAL')
        self.assertFalse(result['emergency'])
        records = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertTrue(any(e['reason'] == 'manual_sos' for e in records))

    def test_local_timer_without_any_host_messages(self):
        self.arm()
        warning = self.wait(lambda e: e['state'] == 'SENSOR_FAULT', timeout=4)
        emergency = self.wait(lambda e: e['state'] == 'EMERGENCY', timeout=4)
        self.assertGreaterEqual(warning['uptime_ms'], 3000)
        self.assertGreaterEqual(emergency['uptime_ms'], 6000)
        self.assertLess(emergency['uptime_ms'], 6500)

    def test_malformed_stale_replayed_and_oversized(self):
        self.arm()
        self.assertEqual(self.send('HB 1001')['cause'], 'event_rejected')
        invalid = self.send('TEL 0 91 0 0')
        self.assertFalse(invalid['sensor_ok'])
        self.assertEqual(invalid['event_sequence'], self.seq)
        self.assertNotEqual(invalid['event_sequence'], invalid['sequence'])
        self.assertEqual(self.send('SOS extra')['cause'], 'event_rejected')
        self.process.stdin.write('1 1 SOS\n' + 'x' * 2000 + '\n')
        self.process.stdin.flush()
        self.wait(lambda e: e['rejected'] >= 5)
        self.assertEqual(self.send('SOS')['state'], 'EMERGENCY')


class BridgeTests(unittest.TestCase):
    def test_api_dashboard_disconnect_and_origin_protection(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'build') as directory:
            simulator = Simulator([EXE, str(Path(directory) / 'engine.jsonl')])
            server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(simulator))
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            base = f'http://127.0.0.1:{server.server_port}'
            try:
                end = time.monotonic() + 3
                while not simulator.status()['connected'] and time.monotonic() < end: time.sleep(0.05)
                with urllib.request.urlopen(base + '/') as response:
                    self.assertIn(b'Every signal matters', response.read())
                request = urllib.request.Request(base + '/api/command', data=b'{"action":"sos"}', headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(request) as response: self.assertEqual(response.status, 200)
                # No dashboard HTTP requests: simulator and engine continue independently.
                time.sleep(1.2)
                self.assertEqual(simulator.status()['engine']['state'], 'SAFE_STATE')
                request = urllib.request.Request(base + '/api/command', data=b'{"action":"recover"}',
                                                 headers={'Content-Type':'application/json', 'Origin':'https://untrusted.example'})
                with self.assertRaises(urllib.error.HTTPError) as error: urllib.request.urlopen(request)
                self.assertEqual(error.exception.code, 403)
                simulator.process.terminate(); simulator.process.wait(timeout=3)
                time.sleep(0.1)
                self.assertFalse(simulator.status()['connected'])
            finally:
                server.shutdown(); server.server_close(); thread.join(); simulator.close()
                simulator.process.stdout.close()


if __name__ == '__main__': unittest.main(verbosity=2)
