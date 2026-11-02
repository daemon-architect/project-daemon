import pathlib,json,sys,time,hashlib
D=pathlib.Path(__file__).parent;sys.path.insert(0,str(D));import environment_maintenance as m
b=json.loads((D/'infrastructure-baseline-local.json').read_text());v=json.loads((D/'infrastructure-current-private.json').read_text());assert time.time()-(D/'infrastructure-current-private.json').stat().st_mtime<900
assert v['cerberus']['boot']!=b['cerberus']['boot'] and v['cerberus']['dns_running'] and v['cerberus']['filter_enabled'] and v['cerberus']['wireguard_available'] and v['cerberus']['wireguard_interfaces']==b['cerberus']['wireguard_interfaces']
for name in ['arrakis','caladan']:assert v[name]['boot_id']!=b[name]['boot_id'] and m.healthy_nas(v[name])
assert m.uptime_seconds(v['relayx'])>0 and m.uptime_seconds(v['relayx'])<m.uptime_seconds(b['relayx']['uptime'])
code=r'''import json,pathlib,runpy,hashlib,os,time
ns=runpy.run_path('/usr/local/sbin/daemon-environment-maintenance-20261102',run_name='maintenance_schedule_restoration');p=pathlib.Path('/usr/local/sbin/daemon-environment-maintenance-20261102');assert hashlib.sha256(p.read_bytes()).hexdigest()=='843e3269b5026203effe6c533b83763e2a717ffef50e02a12629c609e29c9cd5'
cfg=json.loads(ns['PLAN'].read_text());state=json.loads(ns['STATUS'].read_text());assert state['phase']=='BOOT_ACCEPTANCE_FAILED' and ns['boot']()!=cfg['boot_id'] and os.uname().release==cfg['required_kernel'];assert ns['running']()==set(ns['STOP_ORDER'])
cp=json.loads(pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/consumers.json').read_text())
for mount in cp['mounts']:assert ns['command'](['findmnt','-rn','-M',mount['target'],'-t',mount['type'],'-o','SOURCE'])==mount['source']
functional=ns['ctrl']("import pathlib,json,time;v=json.loads(pathlib.Path('/var/lib/phoenix-functional/current.json').read_text());print(json.dumps({'healthy':v['state']=='healthy' and len(v['checks'])==39 and all(x['state']=='pass' for x in v['checks']),'fresh':0<=time.time()-v['observed_at']<=240}))")
assert functional['healthy'] and functional['fresh']
root=ns['BASE'];receipt=root/'schedule-restoration.json'
if receipt.exists():print(receipt.read_text());raise SystemExit(0)
policy=ns['ctrl'](ns['HOLD'],{'action':'release'},180);ns['ctrl'](ns['RESUME_CTRL'],timeout=90)
for unit in cfg['resume_units']:ns['command'](['systemctl','start','--no-block',unit])
result={'observed_at':time.time(),'captured_schedules_restored':True,'original_installation_policy_restored':True,'original_maintenance_hold_retained':policy['maintenance_hold'],'functional_checks':39,'guest_count':len(ns['running']()),'network_mount_count':len(cp['mounts']),'acceptance_state_preserved':state['phase'],'reboots_requested':False};ns['atomic'](receipt,result);state['schedule_restoration']=result;ns['atomic'](ns['STATUS'],state);print(json.dumps(result))
'''
r=m.t.host('forge',code,{},timeout=330);(D/'captured-schedules-restored-local.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
