"""Fingerprint deployed Phoenix code, excluding runtime data and configuration contents."""
import hashlib,json,pathlib,time
VERSION='2026.10.18.1'
def collect(web,api):
 rows=[]
 for label,root,suffixes in [('web',pathlib.Path(web),{'.js','.css','.html'}),('api',pathlib.Path(api),{'.py'})]:
  for p in sorted(root.rglob('*')):
   if p.is_symlink() or not p.is_file() or p.suffix not in suffixes or any(x in p.parts for x in ['__pycache__','.venv','node_modules']):continue
   name=label+'/'+p.relative_to(root).as_posix()
   rows.append({'file':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 return {'version':VERSION,'generated_at':time.time(),'git_tag':'phoenix/'+VERSION,'files':rows,'scope':'Deployed frontend JS/CSS/HTML and API Python fingerprints. Runtime data, secrets and configuration contents excluded. Hashes establish artifact identity, not full-source rebuild coverage.'}
if __name__=='__main__':print(json.dumps(collect('/opt/daemon/phoenix-next/web','/opt/daemon/phoenix/api'),indent=2))
