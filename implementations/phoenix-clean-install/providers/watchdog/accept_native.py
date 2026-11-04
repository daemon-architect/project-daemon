#!/usr/bin/python3
"""Root-only owned-prefix proof; no production control or live failures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import uuid
from install import install

BASE=Path(__file__).resolve().parent
LIVE_BARRIER=r'''
import importlib.util,json,pathlib,subprocess,sys,time
v=json.loads(sys.argv[1]);p=pathlib.Path(v['prefix'])/'usr/local/lib/daemon/watchdog_supervision.py'
spec=importlib.util.spec_from_file_location('native_watchdog',p);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
if v.get('fixture'):w.UNIT=v['fixture']
queries={('systemctl','is-enabled',w.UNIT+'.timer'),('systemctl','is-active',w.UNIT+'.timer'),('systemctl','is-active',w.UNIT+'.service')}
controls={('systemctl','start','--no-block',w.UNIT+'.timer'),('systemctl','start','--no-block',w.UNIT+'.service')} if v.get('fixture') else set()
calls=[]
def guarded(args):
 key=tuple(args)
 if key[:1]==('logger',):return 0,''
 if key not in queries|controls:raise RuntimeError('Forbidden proof command')
 calls.append(key)
 p=subprocess.run(args,capture_output=True,text=True,timeout=10);return p.returncode,p.stdout.strip()
result=w.main(run=guarded)
print(json.dumps({'state':result['state'],'reason':result['reason'],'action':result['action'],'guardian_state':result['guardian_state'],'recovery_enabled':result['policy']['recovery_enabled'],'recovery_history_valid':result['policy']['recovery_history_valid'],'controls':sum(x in controls for x in calls),'forbidden_commands':0}))
'''

def run(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=20)
    if p.returncode:raise RuntimeError('Owned native acceptance command failed')
    return p.stdout

def prove(input_state_dir):
    if os.geteuid()!=0:raise PermissionError('Root native acceptance required')
    state=Path(input_state_dir)
    if not state.is_absolute():raise ValueError('Explicit local input directory required')
    production=json.loads((state/'coverage-freshness-current.json').read_text())
    if production.get('available') is not True or time.time()-production['observed_at']>180:raise ValueError('Current guardian input required')
    prefix=Path(tempfile.mkdtemp(prefix='daemon-watchdog-proof-',dir='/var/lib/daemon'))
    name='daemon-watchdog-proof-'+uuid.uuid4().hex[:12]
    paths=[Path('/run/systemd/system')/(name+suffix) for suffix in ['.service','.timer']]
    results=[];created=[];success=False
    def call(label,fixture=False):
        value={'prefix':str(prefix)}
        if fixture:value['fixture']=name
        result=json.loads(run(['/usr/bin/python3','-c',LIVE_BARRIER,json.dumps(value)]));results.append(dict(case=label,**result));return result
    def write(path,value,mode=0o600):path.write_text(json.dumps(value));path.chmod(mode)
    try:
        settings=prefix/'profile.json';write(settings,{'schema':'daemon.watchdog-supervision.v1','mode':'observe','input_state_dir':str(state)})
        install(prefix,settings)
        for label in ['live_observe_1','live_observe_2']:
            r=call(label);assert r['state']=='healthy' and r['controls']==0 and not r['recovery_enabled']
        inputs=prefix/'inputs';inputs.mkdir(mode=0o700);receipt=inputs/'coverage-freshness-current.json'
        write(prefix/'etc/daemon/watchdog-supervision.json',{'schema':'daemon.watchdog-supervision.v1','mode':'recover','input_state_dir':str(inputs)})
        write(receipt,{'available':True,'observed_at':time.time()-1000,'state':'attention'},0o644)
        counter=prefix/'executions';script=prefix/'fixture.py'
        script.write_text('import json,time\nfrom pathlib import Path\np=Path('+repr(str(counter))+')\np.write_text(str((int(p.read_text()) if p.exists() else 0)+1))\nPath('+repr(str(receipt))+').write_text(json.dumps({"available":True,"observed_at":time.time(),"state":"healthy"}))\n')
        definitions=['[Unit]\nDescription=Owned watchdog acceptance fixture\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 '+str(script)+'\n','[Unit]\nDescription=Owned watchdog acceptance fixture timer\n[Timer]\nOnActiveSec=12h\n[Install]\nWantedBy=timers.target\n']
        for path,body in zip(paths,definitions):
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
            with os.fdopen(fd,'w') as f:f.write(body)
            created.append(path)
        run(['systemctl','daemon-reload'])
        r=call('disabled_timer_held',True);assert r['reason']=='schedule_disabled_or_unverified' and r['controls']==0
        run(['systemctl','enable','--runtime',name+'.timer'])
        r=call('stopped_enabled_timer_held',True);assert r['reason']=='schedule_stopped_or_unverified' and r['controls']==0
        run(['systemctl','start',name+'.timer'])
        r=call('one_owned_guardian_refresh',True);assert r['action']=='refresh_queued_awaiting_receipt' and r['controls']==2
        for _ in range(30):
            if counter.exists() and run(['systemctl','show',name+'.service','-p','ActiveState','--value']).strip()=='inactive':break
            time.sleep(0.1)
        assert counter.read_text()=='1'
        r=call('fresh_owned_result',True);assert r['state']=='healthy' and r['controls']==0
        write(receipt,{'available':True,'observed_at':time.time()-1000,'state':'attention'},0o644)
        r=call('cooldown_held',True);assert r['reason']=='recovery_budget_or_cooldown' and r['controls']==0
        history=prefix/'var/lib/daemon/watchdog-supervision/attempts.json'
        write(history,[time.time()-3000,time.time()-2000,time.time()-1000])
        r=call('daily_limit_held',True);assert r['reason']=='recovery_budget_or_cooldown' and r['controls']==0
        history.write_text('invalid history');history.chmod(0o600);before=history.read_bytes()
        r=call('corrupt_history_held_unchanged',True);assert r['reason']=='recovery_history_invalid' and r['controls']==0 and history.read_bytes()==before
        assert counter.read_text()=='1';success=True
    finally:
        if created:
            run(['systemctl','stop',name+'.timer',name+'.service'])
            run(['systemctl','disable','--runtime',name+'.timer'])
            for path in created:path.unlink()
            run(['systemctl','daemon-reload'])
        if success:shutil.rmtree(prefix)
    return {'cases':results,'fixture_executions':1,'owned_prefix_removed':not prefix.exists(),'runtime_fixture_units_removed':all(not p.exists() for p in paths),'fresh_os_accepted':False,'whole_environment_accepted':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input-state-dir',required=True);args=p.parse_args();print(json.dumps(prove(args.input_state_dir)))
