"""Commissioning-only official reference fetch through the existing media UID guard."""
import argparse,hashlib,os,pathlib,resource,runpy,stat,subprocess
from build_ca_reference import PACKAGES
from provenance_context import WORKER,WORKER_SHA256,protected

def main(root):
 if os.geteuid()!=0 or hashlib.sha256(protected(WORKER,1024**2)).hexdigest()!=WORKER_SHA256:raise ValueError('Unknown native publisher owner')
 root.mkdir(mode=0o700,exist_ok=True);st=root.lstat()
 if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077:raise ValueError('Unsafe reference directory')
 ns=runpy.run_path(str(WORKER),run_name='guarded_ca_reference_fetch');_,uid,gid,_=ns['runtime']('Prowlarr');code=ns['FETCH'];anchor="hosts={'api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}"
 if code.count(anchor)!=1:raise ValueError('Unknown fetch transport')
 code=code.replace(anchor,"hosts={'dl.rockylinux.org'}",1)
 for version,digest in PACKAGES.items():
  p=root/('ca-certificates-'+version+'.noarch.rpm')
  if p.exists():
   if hashlib.sha256(protected(p,2*1024**2)).hexdigest()!=digest:raise ValueError('Existing reference differs')
   continue
  ns['guard'](uid);tmp=p.with_suffix('.partial');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(2*1024**2,2*1024**2))
  with os.fdopen(fd,'wb') as f:q=subprocess.run(['python3','-c',code,'https://dl.rockylinux.org/pub/rocky/10/BaseOS/x86_64/os/Packages/c/'+p.name,str(2*1024**2)],stdout=f,stderr=subprocess.DEVNULL,timeout=40,user=uid,group=gid,extra_groups=[],preexec_fn=limit)
  if q.returncode or hashlib.sha256(protected(tmp,2*1024**2)).hexdigest()!=digest:raise ValueError('Official reference unavailable or changed')
  os.replace(tmp,p)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference_directory',type=pathlib.Path);a=p.parse_args();main(a.reference_directory);print('Two pinned reference packages present; signature and complete-scan acceptance still required.')
