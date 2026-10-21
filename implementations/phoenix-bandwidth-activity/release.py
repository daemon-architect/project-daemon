import pathlib,sys,json
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
r=t.host('ctrl',r'''import pathlib,json,shutil,hashlib,time,os
base=pathlib.Path('/opt/daemon/phoenix-next');old=(base/'web').resolve();assert old.name.startswith('bandwidth-activity-')
meta=pathlib.Path('/opt/daemon/state/phoenix/reminders/release.json');d=json.loads(meta.read_text());assert d['version']=='R56'
release=base/'releases/phoenix-R57';assert not release.exists();shutil.copytree(old,release,symlinks=True)
p=release/'index.html';s=p.read_text().replace('Version R56','Version R57').replace('/tag/phoenix/R56','/tag/phoenix/R57');s=s.replace('<tbody>','<tbody><tr><td>R57</td><td>Bandwidth activity correlation and evidence timelines</td><td>2026-10-20</td></tr>',1);p.write_text(s)
f=release/'command.js';f.write_text(f.read_text().replace('Version R56','Version R57'))
rows=[]
for label,root in [('web',release),('api',pathlib.Path('/opt/daemon/phoenix/api'))]:
 for f in sorted(root.rglob('*')):
  if f.is_file() and not f.is_symlink() and f.suffix in ['.js','.css','.html','.py'] and not any(k in f.parts for k in ['node_modules','__pycache__']):rows.append({'file':label+'/'+str(f.relative_to(root)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
manifest={'version':'R57','generated_at':time.time(),'git_tag':'phoenix/R57','files':rows,'scope':'Deployed UI/API hashes; bandwidth collector and probes are separately supplied as source.'}
cp=pathlib.Path('/var/lib/daemon/bandwidth-activity-checkpoints/release-R57');cp.mkdir();shutil.copy2(meta,cp/'release.json');(cp/'previous-web').write_text(str(old))
pathlib.Path('/var/lib/daemon/phoenix-release-manifests/R57.json').write_text(json.dumps(manifest,indent=2))
d.update(version='R57',git_tag='phoenix/R57',file_count=len(rows));tmp=meta.with_suffix('.new');tmp.write_text(json.dumps(d,indent=2));os.chown(tmp,meta.stat().st_uid,meta.stat().st_gid);tmp.chmod(meta.stat().st_mode&511);os.replace(tmp,meta)
link=base/'web.R57';link.symlink_to(release);os.replace(link,base/'web')
print(json.dumps({'version':'R57','manifest':manifest}))
''',timeout=30)
p=pathlib.Path(__file__).parent;(p/'release-R57.json').write_text(json.dumps(r['manifest'],indent=2));print(json.dumps({'version':r['version']}))
