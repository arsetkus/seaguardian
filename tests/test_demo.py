"""Exercise browser-scoped HTTP sessions against host or actual QNX engines.

Set SG_TEST_MODE=qnx to run the same checks through QEMU serial transport.
"""
from http.cookiejar import CookieJar
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from server import SessionPool, make_handler
from store import Store

MODE = os.environ.get('SG_TEST_MODE', 'host')


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'build')
        self.db = Path(self.temp.name) / 'demo.sqlite3'
        self.pool = SessionPool(MODE, max_sessions=2, database=self.db)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.pool))
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'
        self.browser = self.client()

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
        self.pool.close(); self.temp.cleanup()

    def client(self): return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def request(self, path, action=None, browser=None):
        data = json.dumps({'action': action}).encode() if action else None
        request = urllib.request.Request(self.base + path, data=data,
                                          headers={'Content-Type': 'application/json'} if data else {})
        with (browser or self.browser).open(request, timeout=10) as response:
            return json.loads(response.read())

    def wait(self, predicate, timeout=12, browser=None):
        end = time.monotonic() + timeout
        last = None
        while time.monotonic() < end:
            last = self.request('/api/status', browser=browser)
            if predicate(last): return last
            if last['error']: self.fail(last['error'])
            time.sleep(0.15)
        self.fail(f'Expected state not reached: {last}')

    def state(self, value, timeout=12): return self.wait(lambda s: s['connected'] and s['engine']['state'] == value, timeout)

    def action(self, value): return self.request('/api/command', value)

    def test_complete_safety_cycle_and_autonomous_link_loss(self):
        first = self.wait(lambda s: s['connected'] and s['engine']['sensor_ok'])
        if MODE == 'qnx': self.assertTrue(first['engine']['target_platform'].startswith('QNX '))
        self.assertIn('accepted_sequence', self.action('arm'))
        self.action('cruise')
        self.wait(lambda s: s['engine']['speed'] == 12)
        self.action('ack_off'); self.action('sos')
        self.state('EMERGENCY')
        self.action('gps_invalid')
        self.wait(lambda s: not s['engine']['sensor_ok'])
        self.assertEqual(self.request('/api/status')['engine']['state'], 'EMERGENCY')
        self.action('ack_on'); self.state('SAFE_STATE')
        with self.assertRaises(urllib.error.HTTPError): self.action('recover')
        self.action('gps_on')
        self.wait(lambda s: s['engine']['sensor_ok'] and s['engine']['presence_ok'])
        self.action('recover'); self.state('NORMAL')
        self.action('heartbeat_off')
        self.state('WARNING', timeout=5)
        safe = self.state('SAFE_STATE', timeout=5)
        self.assertTrue(any(e['reason'] == 'operator_presence_timeout' for e in safe['history']))
        self.action('heartbeat_on')
        self.wait(lambda s: s['engine']['presence_ok'])
        self.action('recover'); self.state('NORMAL')
        self.action('gps_stale'); self.state('SENSOR_FAULT', timeout=5)
        self.action('gps_on'); self.state('NORMAL')
        self.action('link_off')
        # No dashboard requests during the outage. The QNX timer continues.
        time.sleep(7)
        offline = self.request('/api/status')
        self.assertEqual(offline['engine']['state'], 'EMERGENCY')
        self.assertTrue(offline['connected'])
        self.action('link_on'); self.state('SAFE_STATE')
        self.wait(lambda s: s['engine']['presence_ok'] and s['engine']['sensor_ok'])
        self.action('recover'); self.state('NORMAL')
        recording = self.request('/api/export')
        self.assertGreater(len(recording['records']), 20)
        self.assertTrue(any(e['state'] == 'RECOVERY' for e in recording['records']))

    def test_session_isolation_reset_archive_capacity_and_access(self):
        one = self.wait(lambda s: s['connected'])
        other = self.client()
        two = self.wait(lambda s: s['connected'], browser=other)
        self.assertNotEqual(one['run_id'], two['run_id'])
        self.action('sos'); self.state('SAFE_STATE')
        self.assertEqual(self.request('/api/status', browser=other)['engine']['state'], 'STARTUP')
        with self.assertRaises(urllib.error.HTTPError) as denied:
            self.request('/api/export?run=' + one['run_id'], browser=other)
        self.assertEqual(denied.exception.code, 404)
        with self.assertRaises(urllib.error.HTTPError) as full:
            self.request('/api/status', browser=self.client())
        self.assertEqual(full.exception.code, 503)
        reset = self.action('reset')
        self.assertNotEqual(one['run_id'], reset['run_id'])
        self.wait(lambda s: s['connected'])
        archived = self.request('/api/replay?run=' + one['run_id'])
        self.assertTrue(any(e['emergency'] for e in archived['records']))
        owner = next(owner for owner, sim in self.pool.sessions.items() if sim.run_id == reset['run_id'])
        store = Store(self.db)
        try: self.assertTrue(store.export(owner, one['run_id'])['records'])
        finally: store.close()
        self.action('release')
        # A released slot becomes available to a third independent browser.
        third = self.request('/api/status', browser=self.client())
        self.assertNotEqual(third['run_id'], reset['run_id'])


if __name__ == '__main__': unittest.main(verbosity=2)
