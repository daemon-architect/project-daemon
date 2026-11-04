#!/usr/bin/python3
"""Root-only native component/owned-unit acceptance; never controls production units.

Live contract reads are guarded by a no-control barrier. Recovery tests use only
owned runtime units and an isolated registry. Does not prove a fresh OS or lab.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import pathlib, time, subprocess, shutil
from install import BASE, bundle

def main(input_state_dir, expected_findings=None):
    if os.geteuid() != 0:
        raise PermissionError('Native acceptance requires root')
    runtime = bundle()
    root = BASE.parents[3]
    required = {BASE / 'install.py', BASE / 'SOURCE-MANIFEST.json'}
    manifest = json.loads((BASE / 'SOURCE-MANIFEST.json').read_text())
    required.update(((BASE / row['source']).resolve() for row in manifest['runtime'].values()))
    files = {str(path.relative_to(root)): base64.b64encode(path.read_bytes()).decode() for path in required}
    if expected_findings is None:
        sys.path.insert(0, str(BASE.parents[2] / 'monitoring/collector-autonomy/source'))
        from automation_outcomes import classify
        snapshot = json.loads((Path(input_state_dir) / 'automation-current.json').read_text())
        expected_findings = classify(snapshot.get('hosts'))['security_finding_count']
    v = {'files': files}
    stamp = str(time.time_ns())
    base = pathlib.Path('/var/lib/daemon/provider-proof') / ('freshness-' + stamp)
    base.mkdir(parents=True, mode=448)
    checkout = base / 'checkout'
    prefix = base / 'root'
    state = prefix / 'opt/daemon/state/phoenix'
    private = prefix / 'var/lib/daemon/coverage-freshness'
    unit = 'daemon-freshness-owned-' + stamp
    owned = []
    results = []
    for n, b in v['files'].items():
        p = checkout / n
        assert p.resolve().is_relative_to(checkout.resolve())
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(base64.b64decode(b))
        p.chmod(384)
    source = checkout / 'implementations/phoenix-clean-install/providers/freshness'
    settings = base / 'profile.json'
    settings.write_text(json.dumps({'schema': 'daemon.freshness-guardian.v1', 'mode': 'observe', 'input_state_dir': input_state_dir}))
    settings.chmod(384)
    p = subprocess.run(['python3', str(source / 'install.py'), '--prefix', str(prefix), '--profile', str(settings)], capture_output=True, text=True, timeout=30)
    if p.returncode:
        (base / 'placement-error-private.txt').write_text(p.stderr)
        raise RuntimeError('Fresh guardian placement failed; protected diagnostic retained')
    installed = json.loads(p.stdout)
    assert not (state / 'coverage-freshness-current.json').exists() and (not (private / 'attempts.json').exists())
    worker = prefix / 'usr/local/sbin/daemon-coverage-freshness'
    registry = prefix / 'usr/local/lib/daemon/monitoring_contracts.py'
    canonical_registry = registry.read_text()
    hashes = {str(p.relative_to(prefix)): hashlib.sha256(p.read_bytes()).hexdigest() for p in prefix.rglob('*') if p.is_file() and p.name != 'coverage-freshness.json'}
    runner = base / 'run_case.py'
    runner.write_text("import pathlib,sys,json,runpy\nworker,trace_path,kind,fixture,expect=sys.argv[1:];ns=runpy.run_path(worker,run_name='owned_native_guardian_proof');scope=ns['main'].__globals__;original=scope['command'];trace={'read_commands':0,'recovery_commands':0,'forbidden_commands':0,'error_type':None}\ndef checked(args):\n if args[0]=='systemctl':\n  if args[1] not in ['is-active','is-enabled','show']:\n   if kind!='fixture' or args[1] not in ['start','restart'] or args[-1] not in [fixture+'.service',fixture+'.timer']:\n    trace['forbidden_commands']+=1;raise RuntimeError('Acceptance barrier refused an out-of-scope control')\n   trace['recovery_commands']+=1\n  else:trace['read_commands']+=1\n elif args[0]!='logger':raise RuntimeError('Acceptance barrier refused an unknown command')\n return original(args)\nscope['command']=checked\ntry:scope['main']()\nexcept Exception as error:\n trace['error_type']=type(error).__name__\n if expect!='ValueError' or not isinstance(error,ValueError):raise\nfinally:pathlib.Path(trace_path).write_text(json.dumps(trace))\nif expect=='ValueError' and trace['error_type']!='ValueError':raise RuntimeError('Expected refusal was not raised')\n")
    runner.chmod(384)

    def execute(label, kind='observe', expect='none'):
        trace = private / ('trace-' + label + '.json')
        job = 'daemon-freshness-build-' + stamp + '-' + str(len(results) + 1)
        args = ['systemd-run', '--unit=' + job, '--wait', '--quiet', '--collect', '--property=Type=oneshot', '--property=NoNewPrivileges=yes', '--property=PrivateTmp=yes', '--property=ProtectSystem=strict', '--property=ProtectHome=yes', '--property=PrivateDevices=yes', '--property=RestrictAddressFamilies=AF_UNIX', '--property=ReadWritePaths=' + str(state) + ' ' + str(private), '--property=MemoryMax=256M', '--property=TimeoutStartSec=120', '/usr/bin/python3', str(runner), str(worker), str(trace), kind, unit, expect]
        q = subprocess.run(args, capture_output=True, text=True, timeout=150)
        if q.returncode:
            (base / ('error-' + label + '-private.txt')).write_text(q.stderr)
            raise RuntimeError('Native guardian proof failed; protected diagnostic retained')
        data = json.loads(trace.read_text())
        assert data['forbidden_commands'] == 0
        if expect == 'none':
            current = json.loads((state / 'coverage-freshness-current.json').read_text())
            data.update(state=current['state'], checks=len(current['checks']), actions=[x['action'] for x in current['checks'] if x['name'] != 'Watchdog supervision'], recovery_enabled=current['policy']['recovery_enabled'], finding_count=sum((x.get('finding_count', 0) for x in current['checks'])), check_states={x['name']: x['state'] for x in current['checks']})
        data['case'] = label
        results.append(data)
        return data
    try:
        for label in ['live-observe-1', 'live-observe-2']:
            r = execute(label)
            assert r['state'] == 'healthy' and r['checks'] == 21 and (not r['recovery_enabled']) and (r['recovery_commands'] == 0) and (r['finding_count'] == expected_findings)
        fixture = state / 'fixture'
        fixture.mkdir()
        (fixture / 'watchdog-supervision-current.json').write_text(json.dumps({'observed_at': time.time(), 'state': 'healthy'}))
        fixture_worker = base / 'fixture_worker.py'
        fixture_worker.write_text('import pathlib,json,time\np=pathlib.Path(' + repr(str(fixture)) + ');(p/"input.json").write_text(json.dumps({"available":True,"observed_at":time.time()}))\nwith (p/"executions.jsonl").open("a") as f:f.write(json.dumps({"at":time.time()})+"\\n")\n')
        fixture_worker.chmod(384)
        service = '[Unit]\nDescription=Owned freshness policy acceptance fixture\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 ' + str(fixture_worker) + '\nNoNewPrivileges=yes\nProtectSystem=strict\nReadWritePaths=' + str(fixture) + '\n'
        timer = '[Unit]\nDescription=Owned freshness acceptance timer\n[Timer]\nOnActiveSec=1h\nOnUnitInactiveSec=1h\n[Install]\nWantedBy=timers.target\n'
        for suffix, body in [('service', service), ('timer', timer)]:
            path = pathlib.Path('/run/systemd/system') / (unit + '.' + suffix)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 420)
            with os.fdopen(fd, 'w') as f:
                f.write(body)
            owned.append(path)
        subprocess.run(['systemctl', 'daemon-reload'], capture_output=True, check=True, timeout=20)
        profile = prefix / 'etc/daemon/coverage-freshness.json'
        profile.write_text(json.dumps({'schema': 'daemon.freshness-guardian.v1', 'mode': 'recover', 'input_state_dir': str(fixture)}))
        profile.chmod(384)
        registry.write_text("TARGETS=[('owned-a','input.json'," + repr(unit) + ",90,[]),('owned-b','input.json'," + repr(unit) + ",90,[])]\nSUPERVISION_NAME='Watchdog supervision'\nNAMES=frozenset([x[0] for x in TARGETS]+[SUPERVISION_NAME])\n")
        (private / 'attempts.json').write_text('{}')
        r = execute('disabled-held', 'fixture')
        assert r['recovery_commands'] == 0 and all(('not enabled' in x for x in r['actions'])) and (not (fixture / 'executions.jsonl').exists())
        subprocess.run(['systemctl', 'enable', '--runtime', unit + '.timer'], capture_output=True, check=True, timeout=20)
        r = execute('stopped-held', 'fixture')
        assert r['recovery_commands'] == 0 and all(('inactive' in x for x in r['actions'])) and (not (fixture / 'executions.jsonl').exists())
        subprocess.run(['systemctl', 'start', unit + '.timer'], capture_output=True, check=True, timeout=20)
        r = execute('bounded-refresh', 'fixture')
        assert r['recovery_commands'] == 1 and any(('awaiting fresh' in x for x in r['actions']))
        for _ in range(40):
            if (fixture / 'input.json').exists():
                break
            time.sleep(0.1)
        assert (fixture / 'input.json').exists()
        r = execute('fresh-result', 'fixture')
        assert r['state'] == 'healthy' and r['recovery_commands'] == 0
        (fixture / 'input.json').unlink()
        r = execute('shared-cooldown', 'fixture')
        assert r['recovery_commands'] == 0 and all(('cooldown' in x for x in r['actions']))
        now = time.time()
        (private / 'attempts.json').write_text(json.dumps({'owned-a': [now - 1000], 'owned-b': [now - 2000, now - 3000]}))
        r = execute('shared-daily-limit', 'fixture')
        assert r['recovery_commands'] == 0 and all(('daily limit' in x for x in r['actions']))
        (private / 'attempts.json').write_text('not-json')
        r = execute('corrupt-budget-refused', 'fixture', 'ValueError')
        assert r['error_type'] == 'ValueError' and r['recovery_commands'] == 0 and ((private / 'attempts.json').read_text() == 'not-json')
        assert len((fixture / 'executions.jsonl').read_text().splitlines()) == 1
    finally:
        if owned:
            subprocess.run(['systemctl', 'disable', '--runtime', '--now', unit + '.timer'], capture_output=True, timeout=20)
            subprocess.run(['systemctl', 'stop', unit + '.service'], capture_output=True, timeout=20)
            for path in owned:
                if path.exists():
                    path.unlink()
            subprocess.run(['systemctl', 'daemon-reload'], capture_output=True, timeout=20)
            registry.write_text(canonical_registry)
    proof = {'observed_at': time.time(), 'scope': 'Actual fresh component prefix on existing Debian controller. Live21-contract observation has an enforced no-control barrier. Recovery uses only owned runtime units and a synthetic fixture registry. Not fresh OS or production recovery-failure injection.', 'installed': installed, 'results': results, 'runtime_hashes': hashes, 'runtime_fixture_units_removed': all((not p.exists() for p in owned)), 'fixture_service_executions': 1, 'production_source_sha256': hashlib.sha256(pathlib.Path('/usr/local/sbin/daemon-coverage-freshness').read_bytes()).hexdigest() if pathlib.Path('/usr/local/sbin/daemon-coverage-freshness').is_file() else None, 'proof_root': str(base), 'owned_prefix_cleanup_pending': True}
    assert proof['runtime_fixture_units_removed']
    shutil.rmtree(base)
    proof['owned_prefix_cleanup_pending'] = False
    proof.pop('proof_root')
    proof['installed'].pop('prefix')
    return proof
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input-state-dir', required=True)
    parser.add_argument('--expected-findings', type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(main(args.input_state_dir, args.expected_findings), indent=2))
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error_type': type(error).__name__, 'scope': 'Owned component acceptance refused; protected prefix diagnostics may remain; runtime fixture cleanup was attempted.'}), file=sys.stderr)
        raise SystemExit(1)
