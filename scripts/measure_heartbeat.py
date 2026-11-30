"""Repeated real-QNX heartbeat-loss measurements, using guest monotonic times."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import queue
import secrets
import statistics
import subprocess
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--samples',type=int,default=20)
    args=parser.parse_args()
    if not 1 <= args.samples <= 100:parser.error('samples must be 1..100')
    args.output.mkdir(parents=True,exist_ok=False)
    token=secrets.token_hex(24)
    process=subprocess.Popen([sys.executable,'-B',str(ROOT/'app/qnx_adapter.py'),
        '--log-dir',str(args.output/'guest')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
        stderr=(args.output/'adapter-stderr.log').open('w'),text=True,
        env={**os.environ,'SEAGUARDIAN_TOKEN':token})
    events=queue.Queue()
    def read():
        with (args.output/'records.jsonl').open('w') as raw:
            for line in process.stdout:
                raw.write(line);raw.flush()
                events.put(json.loads(line))
        events.put(None)
    reader=threading.Thread(target=read,daemon=True);reader.start()
    sequence=0
    def send(text):
        nonlocal sequence
        sequence+=1
        process.stdin.write(f'1 {sequence} {text}\n');process.stdin.flush()
        return sequence
    def wait_for(predicate,timeout=12,refresh=False):
        end=time.monotonic()+timeout;next_refresh=time.monotonic()+.5
        while time.monotonic()<end:
            if refresh and time.monotonic()>=next_refresh:
                send('HB 0');send('TEL 0 -8 115 0');next_refresh=time.monotonic()+.5
            try:value=events.get(timeout=.1)
            except queue.Empty:continue
            if value is None:raise RuntimeError('Adapter stopped before measurement completed')
            if predicate(value):return value
        raise TimeoutError('Expected guest state not reached')
    result={'started_at_utc':datetime.now(timezone.utc).isoformat(),'samples':[],
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'method':'Guest uptime_ms at accepted HB (age=0) to first WARNING and operator_presence_timeout. Fresh stationary TEL every 500 ms; no HB during each trial. Recovery between trials.',
        'environment':'QNX 8.0 x86_64; QEMU TCG pc/max; 2 vCPU; 512 MiB; one guest, sequential trials',
        'limits':'Guest monotonic simulation time; not host wall-clock or end-to-end latency. Warm trials in one VM; no independent boots, stress distribution, physical hardware or worst-case guarantee.'}
    try:
        first=wait_for(lambda v:v.get('target_platform','').startswith('QNX '))
        result['platform']=first['target_platform']
        send('HB 0');send('TEL 0 -8 115 0');send('ARM '+token)
        wait_for(lambda v:v['state']=='NORMAL')
        for trial in range(args.samples):
            send('TEL 0 -8 115 0');anchor=send('HB 0')
            hb=wait_for(lambda v:v['cause']=='event_accepted' and v['event_sequence']==anchor)
            next_tel=time.monotonic();end=time.monotonic()+12;warning=None;emergency=None
            while time.monotonic()<end:
                if time.monotonic()>=next_tel:
                    send('TEL 0 -8 115 0');next_tel=time.monotonic()+.5
                try:value=events.get(timeout=.1)
                except queue.Empty:continue
                if value is None:raise RuntimeError('Adapter exited during trial')
                if value['state']=='WARNING' and warning is None:warning=value
                if value['reason']=='operator_presence_timeout':emergency=value;break
            if emergency is None or warning is None:raise RuntimeError('Missing warning/emergency transition')
            delay=emergency['uptime_ms']-hb['uptime_ms']
            if delay<6000:raise AssertionError('Premature heartbeat timeout')
            sample={'trial':trial+1,'heartbeat_sequence':anchor,'heartbeat_uptime_ms':hb['uptime_ms'],
                'warning_uptime_ms':warning['uptime_ms'],'warning_delay_ms':warning['uptime_ms']-hb['uptime_ms'],
                'emergency_uptime_ms':emergency['uptime_ms'],'timeout_ms':delay,'overshoot_ms':delay-6000}
            result['samples'].append(sample)
            (args.output/'summary.json').write_text(json.dumps(result,indent=2))
            print(f'TRIAL {trial+1}/{args.samples}: timeout={delay} ms overshoot={delay-6000} ms',flush=True)
            if trial+1<args.samples:
                send('HB 0');send('TEL 0 -8 115 0');send('ACK');send('RECOVER '+token)
                wait_for(lambda v:v['state']=='NORMAL',refresh=True)
        values=sorted(v['timeout_ms'] for v in result['samples'])
        result.update(sample_count=len(values),minimum_ms=min(values),median_ms=statistics.median(values),
            p95_ms=values[math.ceil(.95*len(values))-1],maximum_ms=max(values),p95_method='nearest rank',
            passed=True,finished_at_utc=datetime.now(timezone.utc).isoformat())
    finally:
        process.stdin.close()
        try:process.wait(timeout=6)
        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
        reader.join(timeout=2);process.stdout.close()
        result['adapter_exit_code']=process.returncode
        (args.output/'summary.json').write_text(json.dumps(result,indent=2))
    if process.returncode!=0:raise RuntimeError('Adapter cleanup failed')
    print(json.dumps({k:v for k,v in result.items() if k!='samples'},indent=2),flush=True)


if __name__=='__main__':main()
