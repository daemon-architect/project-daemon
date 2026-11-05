#!/usr/bin/python3
"""Pinned two-asset overlay, default check only. No service restart."""
import argparse,pathlib,hashlib,json,os,shutil,subprocess,time
from patch import script,index
BEFORE={'command.js':'3b7d92e04c675403646b86b2c17ff14a09f17980c40abd4053f4c0b905e3a0b7','index.html':'aca886f83d06a8932de8bde201d68a522384ade628676c753dee42634b68fc63'}
AFTER={'command.js': 'c787ab4287ecfce9265deefa05e0e716ae776d61d99706c7e60edcafb39c763d', 'index.html': 'd6bd7c8535fa2328774e571da4fa3f6745a567491385d3368f9255e551ab5e56'}
ROOT=pathlib.Path('/opt/daemon/phoenix-next/web')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');a=ap.parse_args();assert os.geteuid()==0;files={}
 for name in BEFORE:
  current=ROOT/name;meta=current.lstat();assert current.is_file() and not current.is_symlink() and meta.st_uid==0 and not meta.st_mode&0o022,'Unsafe asset metadata'
 if all((ROOT/n).is_file() and not (ROOT/n).is_symlink() and hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in AFTER.items()):print(json.dumps({'already_installed':True,'changed':False}));return
 for n,transform in [('command.js',script),('index.html',index)]:
  p=ROOT/n;st=p.lstat();assert not p.is_symlink() and p.is_file() and st.st_uid==0 and not st.st_mode&0o022;assert hashlib.sha256(p.read_bytes()).hexdigest()==BEFORE[n],'Unknown source; use current clean payload or rebase';files[n]=transform(p.read_text())
 q=subprocess.run(['node','--input-type=module','--check'],input=files['command.js'],text=True,capture_output=True,timeout=20);assert q.returncode==0
 if not a.apply:print(json.dumps({'ready':True,'changed':False}));return
 cp=pathlib.Path('/var/backups/daemon')/('records-order-'+str(time.time_ns()));cp.mkdir(mode=0o700);manifest={}
 for n,s in files.items():
  p=ROOT/n;st=p.stat();shutil.copy2(p,cp/('before-'+n));manifest[n]={'before_sha256':BEFORE[n],'installed_sha256':hashlib.sha256(s.encode()).hexdigest(),'mode':st.st_mode&0o777,'uid':st.st_uid,'gid':st.st_gid}
 (cp/'ownership.json').write_text(json.dumps(manifest,indent=2));(cp/'ownership.json').chmod(0o600)
 for n,s in files.items():
  p=ROOT/n;st=p.stat();q=p.with_suffix(p.suffix+'.pending');q.write_text(s);q.chmod(st.st_mode&0o777);os.chown(q,st.st_uid,st.st_gid);q.replace(p)
 print(json.dumps({'installed':True,'version':'R69.18','checkpoint':str(cp),'services_restarted':False}))
if __name__=='__main__':main()
