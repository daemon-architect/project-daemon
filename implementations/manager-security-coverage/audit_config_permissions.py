"""Remove world permissions from root-owned audit configuration files; preserve stricter modes."""
import pathlib,stat,os,json,time,subprocess

def apply():
 candidates=[]
 for p in pathlib.Path('/etc/audit').rglob('*'):
  if p.is_symlink() or not p.is_file() or p.suffix not in ['.conf','.rules']:continue
  st=p.stat();assert st.st_uid==0,'Unexpected configuration owner'
  mode=stat.S_IMODE(st.st_mode);new=mode & 0o640
  if mode!=new:candidates.append((p,mode,new))
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('audit-modes-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
 (cp/'modes-before.json').write_text(json.dumps([{'path':str(p),'mode':old} for p,old,new in candidates]))
 try:
  for p,old,new in candidates:p.chmod(new)
  assert subprocess.run(['systemctl','is-active','auditd'],capture_output=True,text=True).stdout.strip()=='active'
  assert all(stat.S_IMODE(p.stat().st_mode)==new for p,old,new in candidates)
 except Exception:
  for p,old,new in candidates:p.chmod(old)
  raise
 return {'changed_files':len(candidates),'audit_active':True,'service_restart':False,'rollback':str(cp),'observed_at':time.time()}
if __name__=='__main__':print(json.dumps(apply()))
