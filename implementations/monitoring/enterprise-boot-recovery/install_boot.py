#!/usr/bin/python3
# Root entry point extracted from the reviewed deployment orchestration.
import pathlib,json,sys,subprocess,time,hashlib,importlib.util,os
v=json.load(sys.stdin)
def run(a,timeout=30):
 p=subprocess.run(a,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Failed '+a[0])
 return p.stdout.strip()
expected={100:'ARGUS-01',501:'DAEMON-CA-ISSUING',521:'DAEMON-LOG-01',522:'DAEMON-MON-1',523:'DAEMON-CTRL-01',525:'DAEMON-WAZUH-01',529:'PLEX-01',531:'MEDIA-OPS-01',532:'MEDIA-DOWNLOAD-01',540:'daemon-ops-01',541:'DAEMON-GIT-01'}
rows=json.loads(run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json']));running={x['vmid'] for x in rows if x.get('node')=='forge-01' and x.get('status')=='running'};assert set(expected)<=running,'All approved guests must already be running for a non-disruptive deployment'
assert run(['systemctl','show','daemon-media-boot-recovery.service','-p','ActiveState','--value']) not in ['active','activating']
policy={'version':1,'guests':[]}
for vm in [501,523,521,522,525,100,529,531,532,541,540]:
 c=json.loads(run(['pvesh','get','/nodes/forge-01/qemu/'+str(vm)+'/config','--output-format','json']));assert c.get('name')==expected[vm] and c.get('onboot')==1 and not c.get('template') and not c.get('lock');r={'vmid':vm,'name':expected[vm],'storage_ids':['local-lvm'],'up_seconds':0}
 for p in c.get('startup','').split(','):
  if p.startswith('up='):r['up_seconds']=int(p[3:])
 if vm in [529,531,532]:
  hook=c['hookscript'];path=pathlib.Path(run(['pvesm','path',hook]));st=path.stat();assert st.st_uid==0 and not st.st_mode&0o022;r.update(hookscript=hook,guard_path=str(path),guard_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 policy['guests'].append(r)
config=pathlib.Path('/etc/daemon/enterprise-boot-recovery.json');assert not config.exists(),'New policy already exists; inspect before replacing'
cp=pathlib.Path('/var/backups/daemon')/('enterprise-boot-recovery-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
files={'/usr/local/sbin/daemon-media-boot-recovery':v['source'],'/etc/systemd/system/daemon-media-boot-recovery.service':v['service'],'/etc/systemd/system/daemon-media-boot-recovery.timer':v['timer'],str(config):json.dumps(policy,indent=2)};meta=[]
for i,(name,body) in enumerate(files.items()):
 p=pathlib.Path(name);meta.append({'path':name,'existed':p.exists(),'mode':p.stat().st_mode&0o777 if p.exists() else None,'backup':str(i)})
 if p.exists():(cp/str(i)).write_bytes(p.read_bytes())
(cp/'manifest.json').write_text(json.dumps(meta,indent=2));(cp/'manifest.json').chmod(0o600)
for name,body in files.items():
 p=pathlib.Path(name);p.parent.mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+'.new');q.write_text(body);q.chmod(0o600 if p==config else 0o750 if name.startswith('/usr/local/sbin') else 0o644);q.replace(p)
# Validate the exact installed policy and all guest identities before enabling actions.
import types
m=types.ModuleType('native_boot_recovery');exec(compile(v['source'],'native_boot_recovery','exec'),m.__dict__);assert m.verified_policy()['version']==1
assert all(m.guest_configuration(r)['identity_ok'] for r in policy['guests'])
base=pathlib.Path('/var/lib/daemon/enterprise-boot-recovery');base.mkdir(mode=0o755,parents=True,exist_ok=True);private=base/'private';private.mkdir(mode=0o700,exist_ok=True);assert not (private/'state.json').exists()
state={'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'seen_running':sorted(set(expected)&running),'failed_starts':{},'events':[]};(private/'state.json').write_text(json.dumps(state));(private/'state.json').chmod(0o600)
run(['systemd-analyze','verify','/etc/systemd/system/daemon-media-boot-recovery.service','/etc/systemd/system/daemon-media-boot-recovery.timer'],30);run(['systemctl','daemon-reload']);run(['systemctl','enable','--now','daemon-media-boot-recovery.timer']);run(['systemctl','start','daemon-media-boot-recovery.service'],100)
receipt=json.loads((base/'current.json').read_text());assert receipt['state']=='healthy' and len(receipt['checks'])==11 and receipt['start_attempt_count']==0
print(json.dumps({'deployed':True,'checkpoint':str(cp),'approved_enterprise_guests':11,'current_start_attempts':0,'state':receipt['state'],'receipt':receipt,'policy':policy,'source_sha256':hashlib.sha256(v['source'].encode()).hexdigest()}))
