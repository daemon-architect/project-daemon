#!/usr/bin/python3
"""Fresh configured-base installation only. Existing controllers use upgrade_existing.py."""
import grp,hashlib,json,os,pathlib,subprocess,tempfile
B=pathlib.Path(__file__).resolve().parent
CONFIG=pathlib.Path('/etc/daemon/delivery-provider/site.json')
UNIT=pathlib.Path('/etc/systemd/system/daemon-coverage-receipts.service')
TIMER=pathlib.Path('/etc/systemd/system/daemon-coverage-receipts.timer')
POLICY=pathlib.Path('/etc/systemd/system/daemon-coverage-receipts.service.d/20-explicit-peers.conf')
STATE=pathlib.Path('/var/lib/phoenix-delivery')
LEGACY=pathlib.Path('/opt/daemon/state/phoenix/coverage-remediation-current.json')
DENY='[Service]\nIPAddressAllow=\nIPAddressDeny=\nIPAddressDeny=any\n'
def run(*args):return subprocess.run(args,capture_output=True,text=True,check=True,timeout=95)
def payload():
 rows=[]
 for source,destination,mode in [('delivery_assurance.py','/usr/local/lib/daemon/delivery_assurance.py',0o644),('delivery_query.py','/usr/local/libexec/daemon-delivery-query.py',0o755),('daemon-coverage-receipts','/usr/local/sbin/daemon-coverage-receipts',0o755),(UNIT.name,str(UNIT),0o644),(TIMER.name,str(TIMER),0o644)]:
  raw=(B/source).read_bytes();rows.append({'source':source,'destination':destination,'mode':mode,'sha256':hashlib.sha256(raw).hexdigest()})
 return rows

def put(path,raw,mode,uid=0,gid=0):
 path=pathlib.Path(path);path.parent.mkdir(mode=0o755,parents=True,exist_ok=True);fd,name=tempfile.mkstemp(prefix='.delivery-',dir=path.parent)
 try:
  os.fchmod(fd,mode);os.fchown(fd,uid,gid)
  with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)

def unconfigured():return {'schema_version':1,'available':False,'observed_at':None,'state':'unconfigured','hosts':[],'error':'Explicit protected transport configuration has not been activated.'}

def main():
 if os.geteuid()!=0:raise PermissionError('Root required')
 gid=grp.getgrnam('phoenix-web').gr_gid;rows=payload()
 if any(pathlib.Path(r['destination']).exists() or pathlib.Path(r['destination']).is_symlink() for r in rows) or CONFIG.parent.exists() or STATE.exists() or LEGACY.exists() or LEGACY.is_symlink() or POLICY.exists():raise ValueError('Existing provider requires guarded upgrade')
 if not LEGACY.parent.is_dir():raise ValueError('Phoenix base state directory required')
 CONFIG.parent.mkdir(mode=0o700,parents=True);STATE.mkdir(mode=0o750);os.chown(STATE,0,gid)
 for row in rows:put(row['destination'],(B/row['source']).read_bytes(),row['mode'])
 put(POLICY,DENY.encode(),0o644);put(STATE/'current.json',(json.dumps(unconfigured())+'\n').encode(),0o640,0,gid);LEGACY.symlink_to(STATE/'current.json');run('systemd-analyze','verify',str(UNIT),str(TIMER));run('systemctl','daemon-reload');run('systemctl','enable','--now',TIMER.name);print(json.dumps({'installed':True,'configured':False,'egress':'deny_all','keys_created_or_copied':False,'source_files':len(rows),'available':False}))
if __name__=='__main__':main()
