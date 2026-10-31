"""Publish a native restart result into existing Phoenix records; never decide acceptance."""
import fcntl,json,math,os,pathlib,re,stat,subprocess,sys,time
STATES={'PASS_BOUNDED_SERVICE_ACCEPTANCE','BOOT_ACCEPTANCE_FAILED','RESTART_ABORTED'}
def atomic(path,value):
 st=path.stat() if path.exists() else None;tmp=path.with_suffix('.restart-pending');tmp.write_text(value);tmp.chmod(stat.S_IMODE(st.st_mode) if st else 0o644)
 if st:os.chown(tmp,st.st_uid,st.st_gid)
 tmp.replace(path)
def tasks(note):
 code=r'''import json,sys
sys.path.insert(0,'/opt/daemon/phoenix/api');import reminders
v=json.load(sys.stdin);rows=reminders.read()['items'];targets=[x['id'] for x in rows if x.get('title')=='Enterprise restart — 1 November 04:00 Eastern']+['29e3d9ced5ef41deabce4dd04b23c755','0bd53793c8924f159af238400892c4dc'];assert len(targets)==3
for identifier in targets:
 old=next(x for x in reminders.read()['items'] if x['id']==identifier);p={k:old.get(k,'') for k in ['id','title','priority','due_at']};p.update(action='update',status='in_progress',notes=v['note'],expected_updated_at=old['updated_at']);reminders.submit(p)
print(json.dumps({'updated':3}))'''
 p=subprocess.run(['runuser','-u','phoenix-web','--','python3','-c',code],input=json.dumps({'note':note}),capture_output=True,text=True,timeout=35)
 return p.returncode==0 and json.loads(p.stdout).get('updated')==3

def record(payload,state,summary,project,update_tasks=tasks):
 stamp=payload.get('observed_at');assert payload.get('state') in STATES and type(stamp) in [int,float] and math.isfinite(stamp) and abs(time.time()-stamp)<=300
 data={'state':payload['state'],'observed_at':stamp,'completion':False,'scope':'Native infrastructure and bounded service acceptance. Client playback, external management, restore and complete Git reconstruction acceptance remain separate.'}
 for key in ['infrastructure_boots_verified','installations_policy_restored','installations_remain_held','installations_require_review']:
  if type(payload.get(key)) is bool:data[key]=payload[key]
 if type(payload.get('guest_count')) is int and 0<=payload['guest_count']<=11:data['guest_count']=payload['guest_count']
 if isinstance(payload.get('host_kernel'),str) and re.fullmatch(r'[0-9.]+-[0-9]+-pve',payload['host_kernel']):data['host_kernel']=payload['host_kernel']
 note='Native Enterprise restart result: '+data['state']+'. '+data['scope']+' Review the current dated receipt. The implementation is published separately; actual postboot evidence still needs Git review. Original integrity reviews remain unresolved; no baseline was accepted.'
 try:data['task_records_updated']=bool(update_tasks(note))
 except Exception:data['task_records_updated']=False
 marker='## E-RESTART-20261101-'+data['state'];section='\n\n'+marker+'\n\n'+note+'\n';text=project.read_text()
 if marker not in text:atomic(project,text+section)
 d=json.loads(summary.read_text());doc=d['document']
 if marker not in doc:
  pos=doc.find('\n## ');assert pos>=0;d['document']=doc[:pos]+section+'\n'+doc[pos:]
 d.setdefault('enterprise_restart_20261101',{}).update(data);d.setdefault('kernel_activation_20261031',{}).update(state=data['state'],observed_at=stamp,host_kernel_activation_pending=0 if data['state']=='PASS_BOUNDED_SERVICE_ACCEPTANCE' else 1);d['updated_at']=stamp
 pending=d.setdefault('git_publication',{}).setdefault('pending',[]);item='Review and publish actual November 1 native boot acceptance; whole-environment reconstruction remains incomplete.'
 if item not in pending:pending.append(item)
 atomic(summary,json.dumps(d,indent=2)+'\n');atomic(state,json.dumps(data,indent=2)+'\n');return {'published':True,'task_records_updated':data['task_records_updated']}
if __name__=='__main__':
 with pathlib.Path('/var/lib/daemon/internet-updates/publication.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);print(json.dumps(record(json.load(sys.stdin),pathlib.Path('/opt/daemon/state/phoenix/environment-restart-current.json'),pathlib.Path('/opt/daemon/state/phoenix/security-improvements-current.json'),pathlib.Path('/opt/daemon/docs/project-daemon/PROJECT-DAEMON-ENTERPRISE-RECORD.md'))))
