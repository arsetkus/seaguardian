"""Record actual commands/results without overwriting historical evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phase', choices=('baseline', 'final'), required=True)
    parser.add_argument('--skip-build', action='store_true')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = ROOT / 'docs/evidence/mission-02' / args.phase / stamp
    out.mkdir(parents=True, exist_ok=False)
    report = {'phase': args.phase, 'started_at_utc': datetime.now(timezone.utc).isoformat(),
              'source_commit': subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT,text=True).strip(),
              'tracked_changes': subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).splitlines(),
              'commands': [], 'artifacts': []}

    def run(name, command, env=None, timeout=240):
        started = datetime.now(timezone.utc).isoformat()
        begin = time.monotonic()
        print(f'RUN {name}', flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT, env={**os.environ, **(env or {}), 'PYTHONDONTWRITEBYTECODE':'1'},
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    errors='replace', timeout=timeout)
            code, output = result.returncode, result.stdout
        except subprocess.TimeoutExpired as exc:
            code, output = 124, str(exc)
        (out / f'{name}.log').write_text(output, encoding='utf-8')
        report['commands'].append({'name':name,'argv':command,'started_at_utc':started,
            'duration_seconds':round(time.monotonic()-begin,3),'exit_code':code,
            'environment_overrides':env or {},'log':f'{name}.log'})
        (out/'validation.json').write_text(json.dumps(report,indent=2))
        print(f'EXIT {name}: {code}', flush=True)
        if code:
            print(output[-4000:],flush=True)
            raise SystemExit(code)

    sdk=Path(os.environ.get('USERPROFILE',''))/'qnx800'
    run('python-version',[sys.executable,'--version'])
    run('node-version',['node','--version'])
    run('zig-version',[str(ROOT/'.tools/ziglang/zig.exe'),'version'])
    run('qemu-version',[str(ROOT/'.tools/qemu/qemu-system-x86_64.exe'),'--version'])
    run('qnx-targets',[str(sdk/'host/win64/x86_64/usr/bin/q++.exe'),'-V'],
        {'QNX_HOST':str(sdk/'host/win64/x86_64'),'QNX_TARGET':str(sdk/'target/qnx'),
         'QNX_CONFIGURATION':str(Path.home()/'.qnx'),'QNX_CONFIGURATION_EXCLUSIVE':str(Path.home()/'.qnx')})
    if not args.skip_build:
        run('build-host',['powershell','-ExecutionPolicy','Bypass','-File','scripts/build.ps1'])
        run('build-qnx',['powershell','-ExecutionPolicy','Bypass','-File','scripts/build-qnx-image.ps1'])
    for rel in ['engine/main.cpp','engine/async_output.hpp','app/qnx_adapter.py','app/process_lifecycle.py',
                'app/server.py','app/web/app.js','qnx/run-tests.sh','qnx/live.sh','qnx/selftest.build',
                'build/seaguardian.exe','build/qnx-x86_64/seaguardian',
                'build/qnx-x86_64/selftest.ifs','build/qnx-x86_64/live.ifs']:
        p=ROOT/rel
        report['artifacts'].append({'path':rel,'sha256':sha(p),'bytes':p.stat().st_size})
    run('host-api-tests',[sys.executable,'-B','-m','unittest','discover','-s','tests','-v'], {'SG_TEST_MODE':'host'})
    # Existing self-test runner normally overwrites logs/qnx-selftest.log.
    # Give it an isolated ROOT and a copy of the current image instead.
    isolated = ROOT/'.recovery'/f'{args.phase}-guest-{stamp}'
    (isolated/'build/qnx-x86_64').mkdir(parents=True)
    shutil.copyfile(ROOT/'build/qnx-x86_64/selftest.ifs',isolated/'build/qnx-x86_64/selftest.ifs')
    code = ("import importlib.util,sys; from pathlib import Path; "
            "s=importlib.util.spec_from_file_location('guest_runner','scripts/run-qnx-selftest.py'); "
            "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
            f"m.ROOT=Path({str(isolated)!r}); "
            f"sys.argv=['guest_runner','--qemu',{str(ROOT/'.tools/qemu/qemu-system-x86_64.exe')!r}]; m.main()")
    run('qnx-selftest',[sys.executable,'-B','-c',code])
    for p in (isolated/'logs').glob('*'):
        shutil.copyfile(p,out/p.name)
    run('qnx-http-tests',[sys.executable,'-B','-m','unittest','discover','-s','tests','-p','test_demo.py','-v'], {'SG_TEST_MODE':'qnx'})
    if args.phase=='final':
        run('dashboard-stale-tests',['node','tests/frontend_state.test.js'])
        run('qnx-lifecycle-tests',[sys.executable,'-B','-m','unittest','discover','-s','tests','-p','test_lifecycle.py','-v'], {'SG_TEST_MODE':'qnx'})
        run('qnx-timing-20',[sys.executable,'-B','scripts/measure_heartbeat.py','--samples','20','--output',str(out/'timing')],timeout=240)
    report['finished_at_utc']=datetime.now(timezone.utc).isoformat()
    report['passed']=all(c['exit_code']==0 for c in report['commands'])
    (out/'validation.json').write_text(json.dumps(report,indent=2))
    print(f'EVIDENCE {out.relative_to(ROOT)}',flush=True)


if __name__=='__main__':main()
