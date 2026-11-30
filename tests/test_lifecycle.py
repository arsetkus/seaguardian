"""Actual QNX/QEMU lifecycle tests; skipped in host-only runs."""
import ctypes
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

ROOT=Path(__file__).resolve().parents[1]
QNX=os.environ.get('SG_TEST_MODE')=='qnx'


class Adapter:
    def __init__(self,directory,*options):
        self.directory=Path(directory)
        self.process=subprocess.Popen([sys.executable,'-B',str(ROOT/'app/qnx_adapter.py'),'--log-dir',str(directory),*options],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
            env={**os.environ,'SEAGUARDIAN_TOKEN':'a'*48})
        self.messages=queue.Queue()
        def read():
            for line in self.process.stdout:
                self.messages.put(json.loads(line))
        self.reader=threading.Thread(target=read);self.reader.start()

    def ready(self):return self.messages.get(timeout=12)

    def metadata(self):return json.loads((self.directory/'adapter-status.json').read_text())

    def close(self):
        if not self.process.stdin.closed:self.process.stdin.close()
        try:self.process.wait(timeout=6)
        except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=3)
        self.reader.join(timeout=2)
        self.process.stdout.close();self.process.stderr.close()


def child_handle(pid):
    from ctypes import wintypes as w
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];kernel.OpenProcess.restype=w.HANDLE
    kernel.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD];kernel.WaitForSingleObject.restype=w.DWORD
    kernel.TerminateProcess.argtypes=[w.HANDLE,w.UINT];kernel.TerminateProcess.restype=w.BOOL
    kernel.CloseHandle.argtypes=[w.HANDLE]
    handle=kernel.OpenProcess(0x100001,False,pid) # SYNCHRONIZE | TERMINATE
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    return kernel,handle


@unittest.skipUnless(QNX,'Requires SG_TEST_MODE=qnx; these are not host-only QNX claims')
class QnxLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'build');self.adapter=None
    def tearDown(self):
        if self.adapter:self.adapter.close()
        self.temp.cleanup()
    def start(self,*options):
        self.adapter=Adapter(self.temp.name,*options);return self.adapter

    def test_boot_abort_is_bounded_and_not_reported_as_boot_failure(self):
        a=self.start();a.process.stdin.close()
        self.assertEqual(a.process.wait(timeout=6),0)
        self.assertEqual(a.metadata()['stop_reason'],'owner_eof')
        self.assertTrue(a.metadata()['child_reaped'])

    def test_boot_timeout_reaps_child(self):
        a=self.start('--boot-timeout','0.001')
        self.assertEqual(a.process.wait(timeout=6),5)
        self.assertEqual(a.metadata()['stop_reason'],'boot_timeout')
        self.assertTrue(a.metadata()['child_reaped'])

    @unittest.skipUnless(os.name=='nt','Kill-on-close ownership is implemented and verified on Windows')
    def test_forced_adapter_termination_kills_owned_qemu(self):
        a=self.start();snapshot=a.ready()
        self.assertTrue(snapshot['target_platform'].startswith('QNX '))
        info=a.metadata();kernel,handle=child_handle(info['qemu_pid'])
        try:
            a.process.terminate();a.process.wait(timeout=5)
            self.assertEqual(kernel.WaitForSingleObject(handle,5000),0,'QEMU must die even if adapter cannot execute finally')
        finally:kernel.CloseHandle(handle)

    def test_actual_serial_socket_disconnect_is_fail_stop(self):
        a=self.start('--disconnect-after','0.4');a.ready()
        self.assertEqual(a.process.wait(timeout=6),5)
        info=a.metadata()
        self.assertEqual(info['stop_reason'],'serial_disconnect')
        self.assertTrue(info['diagnostic_disconnect'])
        self.assertTrue(info['child_reaped'])
        self.assertEqual(info['phase'],'stopped')

    @unittest.skipUnless(os.name=='nt','Windows process handle check')
    def test_unexpected_qemu_exit_is_detected(self):
        a=self.start();a.ready();kernel,handle=child_handle(a.metadata()['qemu_pid'])
        try:
            self.assertTrue(kernel.TerminateProcess(handle,99))
            self.assertEqual(a.process.wait(timeout=6),5)
            # A reset socket can be observed before the OS reports child exit.
            self.assertIn(a.metadata()['stop_reason'],['qemu_exit','serial_eof','transport_error'])
            self.assertTrue(a.metadata()['child_reaped'])
        finally:kernel.CloseHandle(handle)


if __name__=='__main__':unittest.main(verbosity=2)
