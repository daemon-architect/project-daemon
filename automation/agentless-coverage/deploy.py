import sys,json,base64,hashlib
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
root=Path(__file__).parent
assert json.loads((root/'preview-acceptance.json').read_text())['stale_not_healthy']
v={'files':{n:base64.b64encode((root/n).read_bytes()).decode() for n in ['workbench.js','index.html']},'expected':{n:hashlib.sha256((root/(n+'.before')).read_bytes()).hexdigest() for n in ['workbench.js','index.html']}}
code=r'''import json,pathlib,shutil,time,base64,hashlib,os,sys
v=json.load(sys.stdin);base=pathlib.Path('/opt/daemon/phoenix-next');old=(base/'web').resolve();assert old.name=='phoenix-R49'
soc=pathlib.Path('/opt/daemon/phoenix-soc');meta=pathlib.Path('/opt/daemon/state/phoenix/reminders/release.json');assert json.loads(meta.read_text())['version']=='R49'
for n,h in v['expected'].items():assert hashlib.sha256((soc/n).read_bytes()).hexdigest()==h
cp=pathlib.Path('/var/lib/daemon/agentless-coverage-checkpoints')/str(time.time_ns());cp.mkdir(parents=True,mode=0o700)
shutil.copy2(meta,cp/'release.json');(cp/'previous-web.txt').write_text(str(old))
for n in v['files']:shutil.copy2(soc/n,cp/n)
release=base/'releases/phoenix-R50';assert not release.exists();shutil.copytree(old,release)
for n in ['index.html','command.js']:
 p=release/n;s=p.read_text().replace('Version R49','Version R50').replace('/tag/phoenix/R49','/tag/phoenix/R50').replace('?v=R49','?v=R50')
 if n=='index.html':s=s.replace('<tbody>','<tbody><tr><td>R50</td><td>phoenix-R50</td><td>2026-10-19</td></tr>',1)
 p.write_text(s)
try:
 for n,b in v['files'].items():
  p=soc/n;tmp=p.with_suffix('.tmp');tmp.write_bytes(base64.b64decode(b));tmp.chmod(p.stat().st_mode & 0o777);os.chown(tmp,p.stat().st_uid,p.stat().st_gid);os.replace(tmp,p)
 rows=[]
 for label,directory,suffixes in [('web',release,{'.js','.css','.html'}),('api',pathlib.Path('/opt/daemon/phoenix/api'),{'.py'})]:
  for f in sorted(directory.rglob('*')):
   if f.is_symlink() or not f.is_file() or f.suffix not in suffixes or any(x in f.parts for x in ['__pycache__','.venv','node_modules']):continue
   rows.append({'file':label+'/'+f.relative_to(directory).as_posix(),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
 for n in ['workbench.js','index.html']:rows.append({'file':'soc/'+n,'sha256':hashlib.sha256((soc/n).read_bytes()).hexdigest()})
 manifest={'version':'R50','generated_at':time.time(),'git_tag':'phoenix/R50','files':rows,'scope':'Frontend, API and changed Security Onion workbench assets; no runtime state or secrets.'}
 m=pathlib.Path('/var/lib/daemon/phoenix-release-manifests/R50.json');assert not m.exists();m.write_text(json.dumps(manifest,indent=2)+'\n');m.chmod(0o644)
 d=json.loads(meta.read_text());d.update(version='R50',git_tag='phoenix/R50',file_count=len(rows));tmp=meta.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.chmod(meta.stat().st_mode & 0o777);os.chown(tmp,meta.stat().st_uid,meta.stat().st_gid);os.replace(tmp,meta)
 link=base/'web.R50';link.symlink_to(release);os.replace(link,base/'web')
except Exception:
 for n in v['files']:shutil.copy2(cp/n,soc/n)
 shutil.copy2(cp/'release.json',meta)
 raise
print(json.dumps({'revision':'R50','checkpoint':str(cp),'manifest':manifest,'service_restarts':0}))'''
r=t.host('ctrl',code,v,timeout=50);(root/'release-R50.json').write_text(json.dumps(r.pop('manifest'),indent=2)+'\n');(root/'deployment.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
