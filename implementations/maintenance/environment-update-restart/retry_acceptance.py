import pathlib,json,sys,time,concurrent.futures
D=pathlib.Path(__file__).parent;sys.path.insert(0,str(D));import environment_maintenance as m
from acceptance_revalidation import validate
presence=m.t.host('forge',"import json,pathlib;root=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/host');s=json.loads((root/'current.json').read_text());print(json.dumps({'already_requested':(root/'acceptance-retry-requested.json').exists(),'phase':s['phase']}))",{},timeout=45)
if presence['already_requested']:
 print(json.dumps({'requested':False,**presence}));raise SystemExit(0)
baseline=json.loads((D/'infrastructure-baseline-local.json').read_text());stages=json.loads((D/'current.json').read_text())['stages'];window=tuple(next(x['observed_at'] for x in stages if x['stage']==name) for name in ['RELAYX_REBOOT_REQUESTED','RELAYX_BOOT_VERIFIED']);current={}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
 fs={ex.submit(m.nas_health,n):n for n in ['arrakis','caladan']};fs[ex.submit(m.t.cerberus,m.CERB)]='cerberus';fs[ex.submit(m.switch.call,':put [/system resource get uptime]')]='relayx'
 for f in concurrent.futures.as_completed(fs):current[fs[f]]=f.result()
observed=time.time();proof=validate(baseline,current,time.time(),observed,window,m.uptime_seconds)
code=r'''import pathlib,json,sys,runpy,subprocess,hashlib,shutil,time,os
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/sbin/daemon-environment-maintenance-20261102');assert hashlib.sha256(p.read_bytes()).hexdigest()=='843e3269b5026203effe6c533b83763e2a717ffef50e02a12629c609e29c9cd5';ns=runpy.run_path(str(p),run_name='accepted_recovery_retry');base=ns['BASE'];marker=base/'acceptance-retry-requested.json';state=json.loads(ns['STATUS'].read_text())
if marker.exists():print(json.dumps({'requested':False,'already_requested':True,'phase':state['phase']}));raise SystemExit(0)
assert state['phase']=='BOOT_ACCEPTANCE_FAILED';cfg=json.loads(ns['PLAN'].read_text());assert ns['boot']()!=cfg['boot_id'] and os.uname().release==cfg['required_kernel'];assert ns['running']()==set(ns['STOP_ORDER']);assert set(v['proof'])=={'cerberus','relayx','arrakis','caladan'} and all(x is True for x in v['proof'].values());assert 0<=time.time()-v['observed_at']<=300
cp=json.loads((base.parent/'consumers.json').read_text());assert set(cp['original_vmids'])==set(ns['STOP_ORDER'])
for mount in cp['mounts']:assert ns['command'](['findmnt','-rn','-M',mount['target'],'-t',mount['type'],'-o','SOURCE'])==mount['source']
check=ns['ctrl']("import pathlib,json,time;v=json.loads(pathlib.Path('/opt/daemon/state/phoenix/proton-egress-current.json').read_text());print(json.dumps({'ready':v.get('proton_reachable') is True and v.get('tunnel_probe_passed') is True and v.get('interface_up') is True,'fresh':0<=time.time()-v['observed_at']<=60}))");assert check['ready'] and check['fresh']
backup=base/('acceptance-retry-'+str(time.time_ns()));backup.mkdir(mode=0o700);shutil.copy2(ns['PLAN'],backup/'plan.before.json');shutil.copy2(ns['STATUS'],backup/'state.before.json');ns['atomic'](base/'acceptance-revalidation.json',v);cfg.update(infrastructure_boot_proof=v['proof'],infrastructure_proof_at=v['observed_at']);ns['atomic'](ns['PLAN'],cfg);ns['save']('WAITING_FOR_BOOT_ACCEPTANCE',new_boot_detected=True,revalidation_observed_at=v['observed_at'],prior_failure_preserved=True);ns['atomic'](marker,{'observed_at':time.time(),'prior_phase':state['phase'],'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest()});subprocess.run(['systemctl','start','--no-block','daemon-environment-maintenance-20261102-verify.service'],check=True,capture_output=True,timeout=20);print(json.dumps({'requested':True,'phase':'WAITING_FOR_BOOT_ACCEPTANCE','fresh_infrastructure_revalidation':True,'prior_failure_preserved':True,'new_reboot_requested':False,'observed_at':time.time()}))
'''
r=m.t.host('forge',code,{'observed_at':observed,'proof':proof},timeout=130);(D/'acceptance-retry-launched-local.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
