"""Publish only validated native state; final Git/UI acceptance remains separate."""
import pathlib,json,sys,time,os,fcntl,subprocess,math
ROOT=pathlib.Path('/opt/daemon/state/phoenix')
def put(path,value):
 st=path.stat() if path.exists() else None;q=path.with_suffix('.maintenance-pending');q.write_text(value);q.chmod(st.st_mode&0o777 if st else 0o644)
 if st:os.chown(q,st.st_uid,st.st_gid)
 q.replace(path)
def main():
 v=json.load(sys.stdin);assert v['state'] in ['PASS_BOUNDED_SERVICE_ACCEPTANCE','BOOT_ACCEPTANCE_FAILED','RESTART_ABORTED'] and type(v['observed_at']) in [float,int] and math.isfinite(v['observed_at']) and abs(time.time()-v['observed_at'])<300
 out={k:v[k] for k in ['state','observed_at','guest_count','host_kernel','infrastructure_boots_verified','installations_policy_restored','installations_remain_held','installations_require_review'] if k in v};out['completion']=False;out['scope']='One-time November 2 updates/restart. Native boot/service acceptance; final Phoenix/Git review remains pending.'
 with pathlib.Path('/var/lib/daemon/internet-updates/publication.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);put(ROOT/'environment-restart-current.json',json.dumps(out,indent=2)+'\n');p=ROOT/'security-improvements-current.json';d=json.loads(p.read_text());d['environment_maintenance_20261102']=out;d['updated_at']=time.time();item='Review and publish November 2 update/restart receipts and final displayed service acceptance.';pending=d.setdefault('git_publication',{}).setdefault('pending',[])
  if item not in pending:pending.append(item)
  put(p,json.dumps(d,indent=2)+'\n')
 script="import sys,json;sys.path.insert(0,'/opt/daemon/phoenix/api');import reminders;v=json.load(sys.stdin);r=next(x for x in reminders.read()['items'] if x['id']=='86f90a88cb7546c29b28c80bdf0ad2d1');notes=r['notes']+'\\n\\nNovember2 authorized maintenance: '+v['state']+'. Native result is in the current environment-maintenance receipt; final Git/UI acceptance remains pending.';assert len(notes)<4000;r=reminders.submit({'action':'update','id':r['id'],'title':r['title'],'priority':r['priority'],'due_at':r.get('due_at',''),'status':'in_progress','notes':notes,'expected_updated_at':r['updated_at']});print(json.dumps({'updated':True}))"
 q=subprocess.run(['runuser','-u','phoenix-web','--','python3','-c',script],input=json.dumps(out),capture_output=True,text=True,timeout=25);print(json.dumps({'published':True,'task_records_updated':q.returncode==0}))
if __name__=='__main__':main()
