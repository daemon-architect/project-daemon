"""Root-only activation broker: profile IDs in, sanitized action receipts out."""
import fcntl,grp,json,os,re,subprocess,sys,time,shlex
from pathlib import Path
ROOT=Path('/var/lib/phoenix-proton-profiles');HOLD=ROOT/'activation-hold.json';KEY=Path('/opt/daemon/secrets/cerberus-proton-activation')
sys.path.insert(0,'/opt/daemon/phoenix/execution')
import proton_egress_supervisor as supervisor

def output(v):
 audit=ROOT/'activation-audit.jsonl';record=json.dumps({'observed_at':time.time(),**v});lines=audit.read_text().splitlines()[-199:] if audit.exists() else [];audit.write_text('\n'.join(lines+[record])+'\n');audit.chmod(0o600)
 p=ROOT/'public/activation-status.json';q=p.with_suffix('.pending');q.write_text(json.dumps({'observed_at':time.time(),**v}));os.chown(q,0,grp.getgrnam('phoenix-web').gr_gid);q.chmod(0o640);q.replace(p)
def call(action,profile):
 p=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=8','-i',str(KEY),'root@<CERBERUS_MANAGEMENT_ADDRESS>'],input=json.dumps({'action':action,'profile':profile}),text=True,capture_output=True,timeout=140)
 if p.returncode:raise RuntimeError('Restricted receiver unavailable or refused')
 return json.loads(p.stdout)
def hold():
 HOLD.write_text(json.dumps({'created_at':time.time(),'reason':'Guarded profile activation'}));HOLD.chmod(0o600);supervisor.main()
 for host in supervisor.GUESTS:
  p=supervisor.ssh(host,'/usr/local/sbin/daemon-media-proton-gate.py',timeout=110)
  if p.returncode:raise RuntimeError('Media safety gate failed')
  check="import json,time;from pathlib import Path;d=json.loads(Path('/run/daemon-media-proton-gate.json').read_text());assert d.get('permitted') is False and 0<=time.time()-d['observed_at']<120;print('held')"
  p=supervisor.ssh(host,'python3 -c '+shlex.quote(check),timeout=15)
  if p.returncode or p.stdout.strip()!='held':raise RuntimeError('Media hold not acknowledged')
def main():
 with (ROOT/'activation.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  for path in sorted((ROOT/'activation-requests').glob('*.json'))[:4]:
   if not re.fullmatch('[0-9a-f]{32}',path.stem):continue
   processing=path.with_suffix('.processing');path.replace(processing);path=processing
   ident=None;switch_started=False;release=True
   try:
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd) as f:raw=f.read(513)
    request=json.loads(raw);ident=request.get('profile_id');assert set(request)=={'profile_id'} and isinstance(ident,str) and re.fullmatch('[0-9a-f]{32}',ident)
    profile=json.loads((ROOT/'private'/(ident+'.json')).read_text());assert call('preflight',profile).get('state')=='ready'
    output({'state':'holding_media','profile_id':ident,'message':'Verifying downloader hold before switching.'});hold()
    output({'state':'switching','profile_id':ident,'message':'Switching wg4 and verifying the new tunnel; automatic rollback is armed.'});switch_started=True;release=False
    result=call('activate',profile);release=result.get('state') in ('activated','rolled_back')
    output({**result,'profile_id':ident})
   except Exception:output({'state':'failed','profile_id':ident,'message':'Activation did not complete. '+('Media remains held pending recovery verification.' if switch_started else 'Preflight or media safety checks refused the switch; the tunnel was not changed.')})
   finally:
    path.unlink(missing_ok=True)
    if release:HOLD.unlink(missing_ok=True);supervisor.main()
if __name__=='__main__':main()
