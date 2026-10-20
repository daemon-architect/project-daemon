import sys,json,base64,hashlib
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops')
import tls_logging as t
root=Path(__file__).parent
assert json.loads((root/'preview-acceptance.json').read_text())['javascript_errors']==0
v={'files':{n:base64.b64encode((root/n).read_bytes()).decode() for n in ['command.js','environment.js','environment.css','index.html']},'expected':{n:hashlib.sha256((root/(n+'.before')).read_bytes()).hexdigest() for n in ['command.js','environment.js','environment.css','index.html']}}
code=r'''import json,pathlib,shutil,time,base64,hashlib,os,sys
v=json.load(sys.stdin);base=pathlib.Path('/opt/daemon/phoenix-next');old=(base/'web').resolve();assert old.name=='phoenix-R52'
for n,h in v['expected'].items():assert hashlib.sha256((old/n).read_bytes()).hexdigest()==h,'Live source changed'
meta=pathlib.Path('/opt/daemon/state/phoenix/reminders/release.json');assert json.loads(meta.read_text())['version']=='R52'
cp=pathlib.Path('/var/lib/daemon/environment-controls-checkpoints')/str(time.time_ns());cp.mkdir(parents=True,mode=0o700);shutil.copy2(meta,cp/'release.json');(cp/'previous-web.txt').write_text(str(old))
release=base/'releases/phoenix-R53';assert not release.exists();shutil.copytree(old,release)
for n,data in v['files'].items():(release/n).write_bytes(base64.b64decode(data))
rows=[]
for label,directory,suffixes in [('web',release,{'.js','.css','.html'}),('api',pathlib.Path('/opt/daemon/phoenix/api'),{'.py'})]:
 for f in sorted(directory.rglob('*')):
  if f.is_symlink() or not f.is_file() or f.suffix not in suffixes or any(x in f.parts for x in ['__pycache__','.venv','node_modules']):continue
  rows.append({'file':label+'/'+f.relative_to(directory).as_posix(),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
for n in ['workbench.js','index.html']:rows.append({'file':'soc/'+n,'sha256':hashlib.sha256((pathlib.Path('/opt/daemon/phoenix-soc')/n).read_bytes()).hexdigest()})
manifest={'version':'R53','generated_at':time.time(),'git_tag':'phoenix/R53','files':rows,'scope':'Deployed frontend JS/CSS/HTML and API Python fingerprints; runtime state and secrets excluded.'}
m=pathlib.Path('/var/lib/daemon/phoenix-release-manifests/R53.json');assert not m.exists();m.write_text(json.dumps(manifest,indent=2)+'\n');m.chmod(0o644)
try:
 updated=json.loads(meta.read_text());updated.update(version='R53',git_tag='phoenix/R53',file_count=len(rows));tmp=meta.with_suffix('.tmp');tmp.write_text(json.dumps(updated,indent=2)+'\n');tmp.chmod(meta.stat().st_mode & 0o777);os.chown(tmp,meta.stat().st_uid,meta.stat().st_gid);os.replace(tmp,meta)
 link=base/'web.R53';link.symlink_to(release);os.replace(link,base/'web')
except Exception:
 shutil.copy2(cp/'release.json',meta);link=base/'web.rollback-clarity';link.symlink_to(old);os.replace(link,base/'web');raise
print(json.dumps({'revision':'R53','previous':'R52','checkpoint':str(cp),'manifest':manifest,'api_restart_required':False}))'''
r=t.host('ctrl',code,v,timeout=50)
(root/'release-R53.json').write_text(json.dumps(r.pop('manifest'),indent=2)+'\n');(root/'deployment.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
