"""Fingerprint deployed Phoenix code, excluding runtime data and configuration contents."""
import argparse,hashlib,json,pathlib,re,time
def collect(web,api,version):
 if not re.fullmatch(r'R[1-9][0-9]*',version):raise ValueError('Explicit retained-artifact revision required')
 rows=[]
 for label,root,suffixes in [('web',pathlib.Path(web),{'.js','.css','.html'}),('api',pathlib.Path(api),{'.py'})]:
  for p in sorted(root.rglob('*')):
   if p.is_symlink() or not p.is_file() or p.suffix not in suffixes or any(x in p.parts for x in ['__pycache__','.venv','node_modules']):continue
   name=label+'/'+p.relative_to(root).as_posix()
   rows.append({'file':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 return {'version':version,'generated_at':time.time(),'git_tag':'phoenix/'+version,'files':rows,'scope':'Deployed frontend JS/CSS/HTML and API Python fingerprints. Runtime data, secrets and configuration contents excluded. Hashes establish artifact identity, not full-source rebuild coverage.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--version',required=True);p.add_argument('--web',default='/opt/daemon/phoenix-next/web');p.add_argument('--api',default='/opt/daemon/phoenix/api');a=p.parse_args();print(json.dumps(collect(a.web,a.api,a.version),indent=2))
