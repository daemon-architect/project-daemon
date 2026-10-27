#!/usr/bin/env python3
"""Render address/DNS templates into a new private directory; performs no lab operation."""
import argparse,ipaddress,json,os,pathlib,re,stat

def render(root,site):
 templates=sorted(root.rglob('*.in'));required=set()
 for p in templates:required.update(re.findall(r'\{\{([A-Z][A-Z0-9_]*)\}\}',p.read_text()))
 if set(site)!=required:raise ValueError('Site input keys do not match the explicit template schema')
 if not all(isinstance(v,str) and v and not re.search(r'[\s{}<>\x00-\x1f]',v) for v in site.values()):raise ValueError('Invalid site placeholder value')
 for key,value in site.items():
  if key.endswith('_ADDRESS') or key.endswith('_HOSTKEY_ALIAS'):ipaddress.ip_address(value)
  elif key.endswith('_DNS'):
   if len(value)>253 or not all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',part) for part in value.split('.')):raise ValueError('Invalid DNS name')
  else:raise ValueError('Unrecognized site value type')
 result={}
 for p in templates:
  text=p.read_text()
  for key,value in site.items():text=text.replace('{{'+key+'}}',value)
  if re.search(r'\{\{[A-Z][A-Z0-9_]*\}\}',text):raise ValueError('Unresolved placeholder')
  relative=p.relative_to(root).with_suffix('')
  if relative.suffix=='.py':compile(text,str(relative),'exec')
  if relative.suffix=='.json':json.loads(text)
  result[relative]=text
 return result

def main():
 parser=argparse.ArgumentParser();parser.add_argument('site',type=pathlib.Path);parser.add_argument('output',type=pathlib.Path);args=parser.parse_args();os.umask(0o077)
 st=args.site.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid not in (0,os.getuid()) or st.st_mode&0o077:raise ValueError('Site input must be a private regular file owned by this user or root')
 root=pathlib.Path(__file__).parent;files=render(root,json.loads(args.site.read_text()));args.output.mkdir(mode=0o700)
 for name,text in files.items():
  p=args.output/name;p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);p.write_text(text);p.chmod(0o600)
 print(json.dumps({'rendered_files':len(files),'operations_executed':False}))
if __name__=='__main__':main()
