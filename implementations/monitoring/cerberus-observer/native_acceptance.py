#!/usr/bin/python3
"""Run source-pinned finite local fixtures on FreeBSD; no network or production controls."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import time

BASE=Path(__file__).resolve().parent
CASES={'healthy_output','normal_failure_preserved','exact_output_boundary','output_exceeded',
       'deadline_exceeded','child_group_terminated','kill_after_grace','preexisting_unavailable_preserved',
       'partial_observation_unavailable','expired_global_budget_never_starts'}


def sources():
    manifest=json.loads((BASE/'SOURCE-MANIFEST.json').read_text());out={}
    for name in ['observed_command.php','fixture_cases.php']:
        path=BASE/name
        if path.is_symlink():raise ValueError('Source symlink refused')
        raw=path.read_bytes()
        if len(raw)>65536 or hashlib.sha256(raw).hexdigest()!=manifest['files'][name]:raise ValueError('Fixture source pin mismatch')
        out[name]=raw
    return out


def validate(value):
    if not isinstance(value,dict) or value.get('accepted') is not True:raise ValueError('Native fixture rejected')
    cases=value.get('cases')
    if not isinstance(cases,dict) or set(cases)!=CASES or any(x is not True for x in cases.values()):raise ValueError('Incomplete native cases')
    if value.get('owned_child_still_running') is not False:raise ValueError('Owned child cleanup failed')
    samples=value.get('elapsed_samples')
    if not isinstance(samples,dict) or set(samples)!={'deadline_seconds','child_tree_seconds','kill_grace_seconds'}:raise ValueError('Timing evidence missing')
    for name,number in samples.items():
        if type(number) not in (int,float) or not 0<number<(2 if name=='kill_grace_seconds' else 1.8):raise ValueError('Native command exceeded acceptance bound')
    return value


def run():
    raw=sources()
    if platform.system()!='FreeBSD' or not all(os.access(p,os.X_OK) for p in ['/usr/local/bin/php','/bin/timeout']):
        raise ValueError('Native FreeBSD PHP/timeout prerequisites required')
    prefix=Path(tempfile.mkdtemp(prefix='daemon-observer-fixture-',dir='/var/tmp'));prefix.chmod(0o700)
    for name,data in raw.items():p=prefix/name;p.write_bytes(data);p.chmod(0o600)
    result=None
    try:
        q=subprocess.run(['/bin/timeout','-k','1','20','/usr/local/bin/php',str(prefix/'fixture_cases.php')],
                         capture_output=True,text=True,timeout=24)
        if q.returncode or len(q.stdout)>65536:raise ValueError('Native fixture did not complete')
        result=validate(json.loads(q.stdout))
    except Exception:
        if 'q' in locals():
            p=prefix/'failure-private.log';p.write_text((q.stderr+q.stdout)[-65536:]);p.chmod(0o600)
        return {'accepted':False,'observed_at':time.time(),'private_failure_scope':str(prefix),
                'reason':'Owned native fixture failed; inspect local evidence','production_controls_submitted':0}
    shutil.rmtree(prefix)
    return {'accepted':True,'observed_at':time.time(),'native':result,'fixture_cleanup_verified':not prefix.exists(),
            'source_sha256':{name:hashlib.sha256(data).hexdigest() for name,data in raw.items()},
            'production_controls_submitted':0,'network_requests_submitted':0,
            'scope':'Isolated finite command/output/deadline fixtures; not a production outage or complete environment acceptance.'}


def main():
    try:result=run()
    except (OSError,ValueError,KeyError,TypeError):result={'accepted':False,'reason':'Native source/platform prerequisites failed','production_controls_submitted':0}
    print(json.dumps(result));return 0 if result['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
