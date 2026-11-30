"""Host-only real pipe backpressure and controlled EOF checks."""
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
EXE=ROOT/'build'/('seaguardian.exe' if os.name=='nt' else 'seaguardian')


class EngineHardeningTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'build')
        self.log=Path(self.temp.name)/'audit.jsonl'
        self.process=subprocess.Popen([str(EXE),str(self.log)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            text=True,env={**os.environ,'SEAGUARDIAN_TOKEN':'test'})
        self.sequence=0

    def tearDown(self):
        if not self.process.stdin.closed:self.process.stdin.close()
        try:self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=3)
        self.process.stdout.close();self.temp.cleanup()

    def send(self,text):
        self.sequence+=1
        self.process.stdin.write(f'1 {self.sequence} {text}\n');self.process.stdin.flush()

    def test_eof_latches_transport_failure_then_exits_bounded(self):
        self.send('HB 0');self.send('TEL 0 -8 115 0');self.send('ARM test')
        self.process.stdin.close()
        output=self.process.stdout.read()
        self.assertEqual(self.process.wait(timeout=3),4)
        values=[json.loads(line) for line in output.splitlines()]
        final=values[-1]
        self.assertEqual(final['cause'],'transport_eof')
        self.assertEqual(final['state'],'EMERGENCY')
        self.assertFalse(final['transport_connected'])
        self.assertTrue(final['emergency'])

    def test_blocked_stdout_does_not_block_safety_or_audit(self):
        self.send('HB 0');self.send('TEL 0 -8 115 0');self.send('ARM test')
        # Never read stdout until after its real anonymous pipe fills. Keep
        # input fresh while exceeding pipe capacity, without overflowing input.
        for _ in range(160):
            self.send('HB 0');time.sleep(.01)
        deadline=time.monotonic()+3
        faults=[]
        while time.monotonic()<deadline:
            records=[]
            try:
                for line in self.log.read_text().splitlines():
                    try:records.append(json.loads(line))
                    except ValueError:pass
            except OSError:pass
            faults=[v for v in records if v['cause']=='runtime_io_fault']
            if faults:break
            time.sleep(.05)
        self.assertTrue(faults,'Independent audit must record the fault while stdout is blocked')
        self.assertEqual(faults[0]['state'],'EMERGENCY')
        self.assertLess(faults[0]['uptime_ms'],3000)
        self.assertIsNone(self.process.poll(),'Control process continues while its sink is blocked')
        # Shutdown must not join a writer that is blocked in the kernel.
        self.process.stdin.close()
        self.assertEqual(self.process.wait(timeout=3),4)


if __name__=='__main__':unittest.main(verbosity=2)
