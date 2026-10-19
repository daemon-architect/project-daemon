"""Verify a published Phoenix manifest against local deployed code; never print file contents."""
import argparse,hashlib,json,pathlib

def verify(manifest,web,api):
 roots={'web':pathlib.Path(web).resolve(),'api':pathlib.Path(api).resolve()};bad=[]
 for row in manifest['files']:
  name=pathlib.PurePosixPath(row['file']);parts=name.parts
  if not parts or parts[0] not in roots or '..' in parts or name.is_absolute():raise ValueError('Invalid manifest path')
  p=roots[parts[0]].joinpath(*parts[1:]);resolved=p.resolve()
  if not resolved.is_relative_to(roots[parts[0]]):raise ValueError('Manifest path escapes root')
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:bad.append(row['file'])
 return {'version':manifest['version'],'checked_files':len(manifest['files']),'matches':not bad,'mismatches':bad}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('manifest');p.add_argument('--web',default='/opt/daemon/phoenix-next/web');p.add_argument('--api',default='/opt/daemon/phoenix/api');a=p.parse_args();r=verify(json.loads(pathlib.Path(a.manifest).read_text()),a.web,a.api);print(json.dumps(r));raise SystemExit(0 if r['matches'] else 1)
