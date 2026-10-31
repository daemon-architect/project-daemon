"""Root-only atomic file deployment with bounded API readiness and guarded rollback."""
import argparse,hashlib,json,os,pathlib,ssl,stat,subprocess,time,urllib.request
from build_overlay import checks
HERE=pathlib.Path(__file__).resolve().parent
ORDER=['api/evidence_time.py','api/lab_recovery.py','api/alert_details.py','api/server.py','web/api.js','web/environment.js','web/investigation.js','web/command.js','web/index.html']
ROOTS={'api':pathlib.Path('/opt/daemon/phoenix/api'),'web':pathlib.Path('/opt/daemon/phoenix-next/web')}
def target(name):
 rel=pathlib.PurePosixPath(name);assert name in ORDER;return ROOTS[rel.parts[0]]/rel.name
def sha(raw):return hashlib.sha256(raw).hexdigest()
def put(p,raw,row):
 tmp=p.with_name(p.name+'.review-pending');assert not tmp.exists();tmp.write_bytes(raw);tmp.chmod(row['mode']);os.chown(tmp,row['uid'],row['gid']);tmp.replace(p)
def ready(url,ca):
 context=ssl.create_default_context(cafile=str(ca))
 for _ in range(20):
  try:
   with urllib.request.urlopen(url.rstrip('/')+'/api/v1/session',context=context,timeout=2) as response:d=json.load(response)
   if response.status==200 and type(d.get('authenticated')) is bool:return True
  except Exception:pass
  time.sleep(.5)
 return False
def restart():
 return subprocess.run(['systemctl','restart','phoenix-api.service'],capture_output=True,text=True,timeout=30).returncode==0
def restore(cp,rows,allow_partial=False):
 assert set(rows)==set(ORDER),'Unexpected checkpoint inventory'
 # Validate all inputs before changing any destination.
 for n,r in rows.items():
  p=pathlib.Path(r['path']);assert str(p)==str(target(n)),'Unexpected checkpoint path'
  current=sha(p.read_bytes()) if p.exists() else None
  assert not p.is_symlink() and (current in (r['before'],r['after']) if allow_partial else current==r['after']),'Post-deployment drift; manual review required'
  if r['before'] is not None:assert sha((cp/'original'/n).read_bytes())==r['before'],'Backup hash mismatch'
 for n in reversed(ORDER):
  r=rows[n];p=pathlib.Path(r['path'])
  if r['before'] is None:
   if p.exists():p.unlink()
  elif not p.exists() or sha(p.read_bytes())!=r['before']:put(p,(cp/'original'/n).read_bytes(),r)
def main(a):
 assert os.geteuid()==0,'Root required';assert a.url.startswith('https://'),'Trusted HTTPS required'
 if a.rollback:
  cp=a.rollback.resolve();st=cp.stat();assert st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o700,'Untrusted checkpoint';rows=json.loads((cp/'manifest.json').read_text());restore(cp,rows);ok=restart() and ready(a.url,a.ca);print(json.dumps({'state':'rollback_verified' if ok else 'rollback_readiness_failed'}));assert ok;return
 assert a.candidate and not a.rollback,'Choose candidate or rollback';candidate=a.candidate.resolve();m=json.loads((HERE.parent/'overlay-manifest.json').read_text());assert set(m['before'])==set(ORDER)==set(m['after']);checks(candidate)
 rows={}
 for n in ORDER:
  p=target(n)
  assert not p.is_symlink() and sha((candidate/n).read_bytes())==m['after'][n],'Candidate mismatch'
  before=m['before'][n];assert (not p.exists()) if before is None else sha(p.read_bytes())==before,'Live base mismatch'
  st=p.stat() if p.exists() else None;rows[n]={'path':str(p),'before':before,'after':m['after'][n],'mode':stat.S_IMODE(st.st_mode) if st else 0o644,'uid':st.st_uid if st else 0,'gid':st.st_gid if st else 0}
 cp=pathlib.Path('/var/backups/daemon')/('phoenix-evidence-review-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 for n,r in rows.items():
  if r['before'] is not None:
   p=cp/'original'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(pathlib.Path(r['path']).read_bytes())
 (cp/'manifest.json').write_text(json.dumps(rows,indent=2))
 try:
  for n in ORDER:put(pathlib.Path(rows[n]['path']),(candidate/n).read_bytes(),rows[n])
  ok=restart() and ready(a.url,a.ca)
 except Exception:
  restore(cp,rows,allow_partial=True);recovered=restart() and ready(a.url,a.ca);print(json.dumps({'state':'rolled_back_after_exception','readiness':recovered,'checkpoint':str(cp)}));raise SystemExit(1)
 if not ok:restore(cp,rows);recovered=restart() and ready(a.url,a.ca);print(json.dumps({'state':'rolled_back','readiness':recovered,'checkpoint':str(cp)}));raise SystemExit(1)
 print(json.dumps({'state':'deployed','version':'R69.8','tests':66,'checkpoint':str(cp),'trusted_tls_readiness':True}))
if __name__=='__main__':
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--candidate',type=pathlib.Path);g.add_argument('--rollback',type=pathlib.Path);p.add_argument('--url',required=True);p.add_argument('--ca',required=True,type=pathlib.Path);main(p.parse_args())
