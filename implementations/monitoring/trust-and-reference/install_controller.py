#!/usr/bin/python3
"""Current R69.16-to-R69.17 overlay. Read-only check unless --apply supplied."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,time
from patch import probe,script,index
BEFORE='0c2d7aa8ec24587fb2e1756b5ca1c06df744a00b4ca387a66a37595414112708'
AFTER='8b050f2c000875f391f58efe7e44677b460bac0ca13bd69b134f5cc29d0154e5'
PATHS={'probe':pathlib.Path('/usr/local/lib/daemon/automation_probe.py'),'script':pathlib.Path('/opt/daemon/phoenix-next/web/command.js'),'index':pathlib.Path('/opt/daemon/phoenix-next/web/index.html')}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');a=ap.parse_args();assert os.geteuid()==0,'Run as root'
 for p in PATHS.values():st=p.lstat();assert not p.is_symlink() and p.is_file() and st.st_uid==0 and not st.st_mode&0o022
 h=hashlib.sha256(PATHS['probe'].read_bytes()).hexdigest()
 if h==AFTER:
  assert "const PHOENIX_UI_VERSION='R69.17';" in PATHS['script'].read_text() and '>Version R69.17</button>' in PATHS['index'].read_text();print(json.dumps({'already_installed':True,'changed':False}));return
 assert h==BEFORE,'Unknown collector; stop and rebase';out={PATHS['probe']:probe(PATHS['probe'].read_text()),PATHS['script']:script(PATHS['script'].read_text()),PATHS['index']:index(PATHS['index'].read_text())};compile(out[PATHS['probe']],'automation_probe.py','exec');q=subprocess.run(['node','--input-type=module','--check'],input=out[PATHS['script']],text=True,capture_output=True,timeout=20);assert q.returncode==0,'JavaScript validation failed'
 if not a.apply:print(json.dumps({'ready':True,'changed':False}));return
 cp=pathlib.Path('/var/backups/daemon')/('trust-reference-controller-'+str(time.time_ns()));cp.mkdir(mode=0o700);m={'files':{}}
 for p,s in out.items():
  st=p.stat();shutil.copy2(p,cp/('before-'+p.name));m['files'][str(p)]={'before':'before-'+p.name,'before_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'installed_sha256':hashlib.sha256(s.encode()).hexdigest(),'mode':st.st_mode&0o777,'uid':st.st_uid,'gid':st.st_gid}
 (cp/'ownership.json').write_text(json.dumps(m,indent=2));(cp/'ownership.json').chmod(0o600)
 for p,s in out.items():
  st=p.stat();q=p.with_suffix(p.suffix+'.pending');q.write_text(s);q.chmod(st.st_mode&0o777);os.chown(q,st.st_uid,st.st_gid);q.replace(p)
 subprocess.run(['systemctl','start','--no-block','daemon-autonomy-observer.service'],check=True);print(json.dumps({'installed':True,'version':'R69.17','checkpoint':str(cp),'services_restarted':False}))
if __name__=='__main__':main()
