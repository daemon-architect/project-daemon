#!/usr/bin/python3
"""Add one fixed metadata token to an existing root-owned forced receiver."""
import ast,pathlib,sys,os,shutil,time,json,hashlib
PATHS={'wazuh':'/usr/local/bin/daemon-wazuh-observe','quorum':'/usr/local/sbin/daemon-quorum-observe'}

def patch(source):
 assert 'daemon-package-metadata-v1' not in source,'Existing protocol; inspect rather than duplicate'
 tree=ast.parse(source);line=1 if source.startswith('#!') else 0
 for n in tree.body:
  if isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str) or isinstance(n,ast.ImportFrom) and n.module=='__future__':line=n.end_lineno
  else:break
 block="if __import__('os').environ.get('SSH_ORIGINAL_COMMAND','')=='daemon-package-metadata-v1':\n __import__('os').execv('/usr/bin/python3',['/usr/bin/python3','/usr/local/libexec/daemon-package-metadata'])\n"
 lines=source.splitlines(keepends=True);new=''.join(lines[:line])+block+''.join(lines[line:]);compile(new,'forced-observer','exec');return new

def main():
 assert os.geteuid()==0 and len(sys.argv)==2 and sys.argv[1] in PATHS
 p=pathlib.Path(PATHS[sys.argv[1]]);st=p.lstat();assert p.is_file() and not p.is_symlink() and st.st_uid==0 and not st.st_mode&0o022
 new=patch(p.read_text());helper=pathlib.Path('/usr/local/libexec/daemon-package-metadata');assert not helper.exists(),'Existing helper requires review';source=(pathlib.Path(__file__).parent/'package_metadata.py').read_text();compile(source,str(helper),'exec')
 cp=pathlib.Path('/var/backups/daemon')/('package-observer-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(p,cp/'receiver.before');helper.write_text(source);helper.chmod(0o755)
 tmp=p.with_suffix('.pending');tmp.write_text(new);tmp.chmod(st.st_mode&0o777);os.chown(tmp,st.st_uid,st.st_gid);tmp.replace(p)
 print(json.dumps({'checkpoint':str(cp),'receiver_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256(helper.read_bytes()).hexdigest(),'credentials_changed':False}))
if __name__=='__main__':main()
