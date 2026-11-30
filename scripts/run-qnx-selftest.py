"""Boot a local QNX guest and retain the actual target test transcript."""
import argparse
import json
from pathlib import Path
import queue
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


def summarize(captured):
    text = captured.decode(errors='replace')
    records = []
    for line in text.splitlines():
        if line.strip().startswith('{'):
            records.append(json.loads(line.strip()))
    heartbeat = next(e for e in records if e['sequence'] == 1 and e['cause'] == 'event_accepted')
    emergency = next(e for e in records if e['reason'] == 'operator_presence_timeout')
    delay = emergency['uptime_ms'] - heartbeat['uptime_ms']
    return {'platform': next(line.strip() for line in text.splitlines() if line.startswith('QNX ')),
            'selftest_passed': 'SEAGUARDIAN_QNX_SELFTEST_EXIT=0' in text,
            'timer_process_passed': ('SEAGUARDIAN_QNX_TIMER_EXIT=4' in text if 'SEAGUARDIAN_QNX_TIMER_EXPECTED_EXIT=4' in text else 'SEAGUARDIAN_QNX_TIMER_EXIT=0' in text),
            'complete': 'SEAGUARDIAN_QNX_TESTS_PASSED' in text,
            'heartbeat_receipt_ms': heartbeat['uptime_ms'],
            'emergency_transition_ms': emergency['uptime_ms'],
            'observed_timeout_ms': delay, 'configured_timeout_ms': 6000,
            'timeout_overshoot_ms': delay - 6000, 'sample_count': 1,
            'environment': 'QEMU 11.0.0, TCG, pc, cpu=max, 2 vCPU, 512 MiB RAM',
            'limits': 'Guest monotonic-clock measurement; one run, not a real-time bound or hardware result'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--qemu', default=str(ROOT / '.tools' / 'qemu' / 'qemu-system-x86_64.exe'))
    parser.add_argument('--timeout', type=int, default=120)
    args = parser.parse_args()
    image = ROOT / 'build' / 'qnx-x86_64' / 'selftest.ifs'
    if not image.exists():
        parser.error('Build the image with scripts/build-qnx-image.ps1 first')
    (ROOT / 'logs').mkdir(exist_ok=True)
    transcript = ROOT / 'logs' / 'qnx-selftest.log'
    command = [args.qemu, '-machine', 'pc,accel=tcg', '-cpu', 'max', '-smp', '2',
               '-m', '512', '-kernel', str(image), '-display', 'none', '-serial', 'stdio',
               '-monitor', 'none', '-no-reboot', '-no-shutdown', '-nic', 'none']
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, bufsize=0)
    output = queue.Queue()
    def read():
        while True:
            chunk = process.stdout.read(4096)
            if not chunk:
                output.put(None)
                return
            output.put(chunk)
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    captured = bytearray()
    passed = False
    deadline = time.monotonic() + args.timeout
    try:
        with transcript.open('wb') as log:
            while time.monotonic() < deadline:
                try:
                    chunk = output.get(timeout=min(1, max(0.01, deadline - time.monotonic())))
                except queue.Empty:
                    continue
                if chunk is None:
                    break
                captured.extend(chunk)
                log.write(chunk)
                log.flush()
                print(chunk.decode(errors='replace'), end='', flush=True)
                if b'SEAGUARDIAN_QNX_TESTS_PASSED' in captured:
                    passed = True
                    break
                if b'SEAGUARDIAN_QNX_TESTS_FAILED' in captured:
                    break
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=10)
        reader.join(timeout=2)
        process.stdout.close()
    print(f'\nTarget transcript: {transcript}')
    if not passed:
        raise SystemExit('QNX target tests did not complete successfully; inspect the transcript')
    summary = summarize(captured)
    if not all(summary[key] for key in ('selftest_passed', 'timer_process_passed', 'complete')):
        raise SystemExit('Target result markers are incomplete')
    (ROOT / 'logs' / 'qnx-selftest-summary.json').write_text(json.dumps(summary, indent=2))
    print('QNX target self-test and local heartbeat timeout scenario passed.')
    print(f"Observed timeout: {summary['observed_timeout_ms']} ms; configured: 6000 ms; samples: 1")


if __name__ == '__main__':
    main()
