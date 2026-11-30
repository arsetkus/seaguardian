"""Bounded lifecycle for one isolated QNX guest; never substitutes host logic."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import queue
import re
import select
import socket
import subprocess
import sys
import threading
import time
from process_lifecycle import own_children, stop_child

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--log-dir', type=Path, required=True)
    parser.add_argument('--qemu', default=str(ROOT / '.tools/qemu/qemu-system-x86_64.exe'))
    parser.add_argument('--image', default=str(ROOT / 'build/qnx-x86_64/live.ifs'))
    parser.add_argument('--boot-timeout', type=float, default=30)
    parser.add_argument('--disconnect-after', type=float, help='Diagnostic: close the actual serial socket this many seconds after startup')
    args = parser.parse_args()
    token = os.environ.get('SEAGUARDIAN_TOKEN', '')
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,96}', token): raise SystemExit('Invalid development token format')
    if not 0 < args.boot_timeout <= 120: raise SystemExit('Invalid boot timeout')
    args.log_dir.mkdir(parents=True, exist_ok=True)
    # Must succeed before launching a Windows child. Kept alive until OS exit.
    job = own_children()
    stop = threading.Event()
    pending = queue.Queue(maxsize=128)
    outgoing = queue.Queue(maxsize=256)
    process = None
    serial = None
    listener = None
    initialized = False
    platform = None
    result = {'adapter_pid':os.getpid(), 'qemu_pid':None, 'phase':'starting',
              'ownership':'windows-kill-on-close-job' if job else 'graceful-cleanup-only',
              'started_at_utc':datetime.now(timezone.utc).isoformat()}
    result_lock = threading.Lock()

    def reason(value):
        with result_lock:
            result.setdefault('stop_reason', value)
        stop.set()

    def save_status():
        (args.log_dir/'adapter-status.json').write_text(json.dumps(result, indent=2))

    def read_input():
        try:
            for line in sys.stdin:
                if stop.is_set(): break
                if len(line) > 257:
                    reason('input_oversized'); return
                try: pending.put_nowait(line.rstrip('\r\n').encode('ascii')+b'\r')
                except queue.Full: reason('input_backpressure'); return
        except (OSError, UnicodeError): reason('owner_input_error')
        finally: reason('owner_eof')

    def write_output():
        while not stop.is_set():
            try: line=outgoing.get(timeout=.1)
            except queue.Empty: continue
            try: sys.stdout.write(line+'\n'); sys.stdout.flush()
            except (OSError, BrokenPipeError): reason('owner_output_error'); return

    threading.Thread(target=read_input, daemon=True).start()
    threading.Thread(target=write_output, daemon=True).start()
    boot_deadline=time.monotonic()+args.boot_timeout
    last_json=None
    first_json=None
    code=0
    try:
        listener=socket.socket()
        listener.bind(('127.0.0.1',0)); listener.listen(1); listener.settimeout(.1)
        port=listener.getsockname()[1]
        command=[args.qemu,'-machine','pc,accel=tcg','-cpu','max','-smp','2','-m','512',
                 '-kernel',args.image,'-display','none','-chardev',
                 f'socket,id=sg,host=127.0.0.1,port={port},server=off','-serial','chardev:sg',
                 '-monitor','none','-no-reboot','-no-shutdown','-nic','none']
        with (args.log_dir/'qemu-launch.log').open('wb') as launch_log:
            if not stop.is_set():
                process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=launch_log,
                                         stderr=subprocess.STDOUT, start_new_session=os.name!='nt')
                result['qemu_pid']=process.pid; save_status()
            while process is not None and not stop.is_set() and serial is None:
                if process.poll() is not None: reason('qemu_exit'); break
                if time.monotonic()>=boot_deadline: reason('boot_timeout'); break
                try: serial,_=listener.accept()
                except socket.timeout: continue
            listener.close(); listener=None
            if serial: serial.settimeout(.5)
            buffer=b''
            with (args.log_dir/'qnx-console.log').open('w',encoding='utf-8') as log:
                while serial is not None and not stop.is_set():
                    now=time.monotonic()
                    if process.poll() is not None: reason('qemu_exit'); break
                    if last_json is None and now>=boot_deadline: reason('boot_timeout'); break
                    if last_json is not None and now-last_json>5: reason('controller_output_stale'); break
                    if args.disconnect_after is not None and first_json is not None and now-first_json>=args.disconnect_after:
                        serial.shutdown(socket.SHUT_RDWR)
                        result['diagnostic_disconnect']=True
                        reason('serial_disconnect'); break
                    if initialized and last_json is not None:
                        for _ in range(16):
                            try: serial.sendall(pending.get_nowait())
                            except queue.Empty: break
                    if not select.select([serial],[],[],.05)[0]: continue
                    data=serial.recv(4096)
                    if not data: reason('serial_eof'); break
                    buffer+=data
                    if len(buffer)>65536: reason('serial_frame_oversized'); break
                    while b'\n' in buffer:
                        raw,buffer=buffer.split(b'\n',1)
                        line=raw.decode(errors='replace').strip('\r\x11')
                        if not line: continue
                        log.write(line.replace(token,'[redacted]')+'\n'); log.flush()
                        if line.startswith('QNX '): platform=line
                        if line=='SEAGUARDIAN_QNX_READY' and platform and not initialized:
                            serial.sendall(f'INIT {token}\r'.encode('ascii')); initialized=True
                        if line.startswith('{') and initialized:
                            try: value=json.loads(line)
                            except ValueError: continue
                            if not isinstance(value,dict) or 'state' not in value: continue
                            last_json=time.monotonic(); result['phase']='running'
                            if first_json is None: first_json=last_json
                            value.update(target_platform=platform,transport='QEMU serial / QNX guest',transport_status='connected')
                            try: outgoing.put_nowait(json.dumps(value))
                            except queue.Full: reason('owner_output_backpressure'); break
    except (OSError, subprocess.SubprocessError) as exc:
        result['error_type']=type(exc).__name__
        reason('qemu_exit' if process is not None and process.poll() is not None else 'transport_error')
    finally:
        reason('adapter_exit')
        if serial: serial.close()
        if listener: listener.close()
        result['child_reaped']=stop_child(process)
        result['initialized']=initialized
        result['phase']='stopped'
        result['finished_at_utc']=datetime.now(timezone.utc).isoformat()
        code=0 if result['stop_reason']=='owner_eof' else 5
        result['exit_code']=code
        save_status()
    # Avoid interpreter flushing a blocked daemon writer. OS releases the job
    # handle and any still-running descendants even on a forced adapter kill.
    os._exit(code)


if __name__=='__main__':main()
