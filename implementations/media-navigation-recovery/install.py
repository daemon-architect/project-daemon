#!/usr/bin/python3
"""Guarded existing-proxy repair; no app, firewall, identity or client-data change."""
import argparse,hashlib,json,os,pathlib,shutil,stat,subprocess,tempfile,time
CONFIG=pathlib.Path('/etc/nginx/nginx.conf')
DIRECTORY=pathlib.Path('/usr/share/nginx/html/daemon-media-navigation')
INCLUDE=pathlib.Path('/etc/nginx/daemon-media-navigation.conf')
PREFIX='  location ^~ /requests {'
ANCHOR="   sub_filter '/site.webmanifest' '/$app/site.webmanifest';"
REFERENCE='  include /etc/nginx/daemon-media-navigation.conf;\n'
FILTERS='''   # DAEMON: Seerr's worker belongs only to its application path.
   sub_filter '"/sw.js"' '"/$app/sw.js"';
   sub_filter '/offline.html' '/$app/offline.html';
   sub_filter "const CACHE_NAME = 'offline';" "const CACHE_NAME = 'seerr-offline-requests-v6';";
'''
FILES={'retire-root-sw.js','recover.js','recover.css','recovery.html','nginx-navigation.conf'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def patch_config(text):
 if text.count(PREFIX)!=1 or text.count(ANCHOR)!=1 or REFERENCE in text or '/media-recovery' in text or 'location = /sw.js' in text:raise ValueError('Unknown or already-modified proxy layout')
 a=text.index(PREFIX);b=text.index(ANCHOR)
 if not a<b or "   set $app 'requests';" not in text[a:b] or 'proxy_pass http://daemon_seerr;' not in text[a:b]:raise ValueError('Unexpected requests proxy')
 result=text.replace(PREFIX,REFERENCE+PREFIX,1).replace(ANCHOR,ANCHOR+'\n'+FILTERS.rstrip('\n'),1)
 if result.replace(REFERENCE,'',1).replace('\n'+FILTERS.rstrip('\n'),'',1)!=text:raise ValueError('Changes escaped the declared insertion points')
 return result

def run(*args):return subprocess.run(args,capture_output=True,text=True,check=True,timeout=20)
def replace(path,raw,mode,uid=0,gid=0):
 fd,name=tempfile.mkstemp(prefix='.daemon-navigation-',dir=path.parent)
 try:
  os.fchmod(fd,mode);os.fchown(fd,uid,gid)
  with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)

def apply(assets,expected):
 if os.geteuid()!=0:raise PermissionError('Root required')
 if set(assets)!=FILES:raise ValueError('Exact reviewed asset set required')
 st=CONFIG.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:raise ValueError('Unsafe original configuration')
 before=CONFIG.read_bytes()
 if sha(before)!=expected:raise ValueError('Proxy configuration changed; no write')
 after=patch_config(before.decode()).encode()
 if DIRECTORY.exists() or DIRECTORY.is_symlink() or INCLUDE.exists() or INCLUDE.is_symlink():raise ValueError('Existing navigation paths require review')
 run('nginx','-t','-c',str(CONFIG));pids={u:run('systemctl','show',u,'-p','MainPID','--value').stdout.strip() for u in ['seerr.service','prowlarr.service','radarr.service','sonarr.service']}
 if any(not p.isdigit() or int(p)<=0 for p in pids.values()):raise ValueError('Expected live application processes required')
 check=pathlib.Path('/var/backups/daemon')/('media-navigation-'+str(time.time_ns()));check.mkdir(mode=0o700);shutil.copy2(CONFIG,check/'nginx.conf');os.chmod(check/'nginx.conf',0o600);DIRECTORY.mkdir(mode=0o755)
 try:
  for name,raw in assets.items():
   target=INCLUDE if name=='nginx-navigation.conf' else DIRECTORY/name;replace(target,raw.encode(),0o644)
  run('restorecon','-R',str(DIRECTORY))
  if sha(CONFIG.read_bytes())!=expected:raise ValueError('Concurrent proxy change; configuration not overwritten')
  replace(CONFIG,after,st.st_mode&0o777,st.st_uid,st.st_gid);run('nginx','-t','-c',str(CONFIG));run('systemctl','reload','nginx.service');run('systemctl','is-active','nginx.service')
  if pids!={u:run('systemctl','show',u,'-p','MainPID','--value').stdout.strip() for u in pids}:raise ValueError('Application identity changed during deployment')
 except Exception:
  current=sha(CONFIG.read_bytes())
  if current not in [sha(before),sha(after)]:raise RuntimeError('Concurrent configuration change; stop for checkpoint review') from None
  replace(CONFIG,before,st.st_mode&0o777,st.st_uid,st.st_gid);run('nginx','-t','-c',str(CONFIG));run('systemctl','reload','nginx.service')
  for name,raw in assets.items():
   path=INCLUDE if name=='nginx-navigation.conf' else DIRECTORY/name
   if path.is_file() and not path.is_symlink() and sha(path.read_bytes())==sha(raw.encode()):path.unlink()
  if not any(DIRECTORY.iterdir()):DIRECTORY.rmdir()
  raise
 receipt={'deployed':True,'observed_at':time.time(),'configuration_sha256':sha(after),'previous_configuration_sha256':sha(before),'assets':{name:sha(raw.encode()) for name,raw in assets.items()},'checkpoint':check.name,'application_pids_unchanged':True,'proxy_reload_only':True,'firewall_dns_vpn_or_credentials_changed':False,'source_input':'reviewed assets plus existing protected proxy configuration'};(check/'receipt.json').write_text(json.dumps(receipt,indent=2));os.chmod(check/'receipt.json',0o600);return receipt

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--expected-current-sha256',required=True);args=p.parse_args(argv);base=pathlib.Path(__file__).resolve().parent;print(json.dumps(apply({n:(base/n).read_text() for n in FILES},args.expected_current_sha256)))
if __name__=='__main__':main()
