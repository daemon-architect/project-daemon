"""Known-source R69.12 controller upgrade; standalone read-only evidence remains."""
import argparse,ast,hashlib,json,os,pathlib,shutil,stat,subprocess,time
import patch_configuration as patch_context
PATHS={'probe':('/usr/local/lib/daemon/automation_probe.py','c1fc5a0bd80a0a0f09a3c8f4b65f823610400e286b8d13c71600a309b0d07d0d','0c2d7aa8ec24587fb2e1756b5ca1c06df744a00b4ca387a66a37595414112708'),'script':('/opt/daemon/phoenix-next/web/command.js','465d84398295bc04d2aa248b62cc71ecb6a4e4206465980440ebd4ba378a5a95','85cfeaef9962e856794b151618e11fdd3860f58a11d63b78cb8d37492e537b13'),'index':('/opt/daemon/phoenix-next/web/index.html','4e31ef4581f927e9a810e84f98da9b64ca1c356b626347f7edf9a4b76efe8cdd','5c7ad630b3fce4fe065bb634997afcac32af47b18a58d4207bccda410ae7be90')}

def install(source,apply=False):
 if os.geteuid()!=0:raise ValueError('Root required')
 items={};states=[]
 for key,(name,before,after) in PATHS.items():
  p=pathlib.Path(name);s=p.lstat()
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022:raise ValueError('Unsafe source')
  raw=p.read_text();h=hashlib.sha256(raw.encode()).hexdigest()
  if h not in [before,after]:raise ValueError('Unknown controller source')
  states.append(h==after)
  if h==after:continue
  candidate=patch_context.patch_probe(raw,(source/'configuration_forwarding.py').read_text()) if key=='probe' else getattr(patch_context,'patch_'+key)(raw)
  if hashlib.sha256(candidate.encode()).hexdigest()!=after:raise ValueError('Unexpected candidate')
  if key=='probe':ast.parse(candidate)
  if key=='script':
   q=subprocess.run(['node','--input-type=module','--check'],input=candidate,capture_output=True,text=True,timeout=15)
   if q.returncode:raise ValueError('JavaScript invalid')
  items[key]=(p,s,candidate)
 if any(states) and not all(states):raise ValueError('Mixed controller installation')
 if not apply or all(states):return {'eligible':True,'already_installed':all(states),'changed':False}
 cp=pathlib.Path('/var/backups/daemon')/('phoenix-package-context-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 for key,(p,s,candidate) in items.items():shutil.copy2(p,cp/(key+'.before'))
 for key,(p,s,candidate) in items.items():
  tmp=p.with_name(p.name+'.package-context-pending');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,stat.S_IMODE(s.st_mode))
  with os.fdopen(fd,'w') as f:f.write(candidate);f.flush();os.fsync(f.fileno())
  os.chown(tmp,s.st_uid,s.st_gid);os.replace(tmp,p)
 (cp/'manifest.json').write_text(json.dumps({'files':{k:{'path':n,'before':b,'after':a} for k,(n,b,a) in PATHS.items()}},indent=2));subprocess.run(['systemctl','start','--no-block','daemon-autonomy-observer.service'],check=True,capture_output=True,timeout=10);return {'changed':True,'checkpoint':str(cp),'ui_version':'R69.14'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,default=pathlib.Path(__file__).parent);p.add_argument('--apply',action='store_true');a=p.parse_args();print(json.dumps(install(a.source,a.apply)))
