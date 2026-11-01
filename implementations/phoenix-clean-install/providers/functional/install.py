#!/usr/bin/python3
"""Install fresh functional observation; no application, SSH authorization or API change."""
import argparse,grp,hashlib,json,os,pathlib,shutil,subprocess,time
from policy import validate,dropin
from functional_transport import load_config,protected_file
B=pathlib.Path(__file__).resolve().parent
STATE=pathlib.Path('/var/lib/phoenix-functional')
LEGACY=pathlib.Path('/opt/daemon/state/phoenix/functional-health-current.json')
CONFIG=pathlib.Path('/etc/daemon/functional-assurance.json')
TRANSPORT=pathlib.Path('/etc/daemon/functional-transport.json')
UNITS=pathlib.Path('/etc/systemd/system')
UNIT=UNITS/'daemon-functional-assurance.service'
TIMER=UNITS/'daemon-functional-assurance.timer'
POLICY=UNITS/'daemon-functional-assurance.service.d/90-configured-peers.conf'

def run(*args,timeout=200):return subprocess.run(args,check=True,capture_output=True,text=True,timeout=timeout)
def payload():
 rows=json.loads((B/'SOURCE-PROVENANCE.json').read_text())['files']
 for row in rows:
  raw=(B/row['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'];compile(raw,row['file'],'exec')
 return rows

def put(path,raw,mode,gid=0):
 assert not path.exists() and not path.is_symlink();path.parent.mkdir(parents=True,exist_ok=True);fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 os.chown(path,0,gid);path.chmod(mode)

def unavailable():return {'schema_version':1,'available':False,'state':'unavailable','checks':[],'scope':'Functional provider has not yet produced configured observations.','limits':['No configured probe, receipt or application health is implied.']}

def main():
 p=argparse.ArgumentParser();p.add_argument('--unconfigured',action='store_true');p.add_argument('--configuration',type=pathlib.Path);p.add_argument('--transport',type=pathlib.Path);p.add_argument('--resolver',action='append',default=[]);a=p.parse_args();assert os.geteuid()==0;assert a.unconfigured != bool(a.configuration and a.transport);assert not a.unconfigured or not any([a.configuration,a.transport,a.resolver]);assert 'PHOENIX_DEPLOYMENT_MODE=read_only' in pathlib.Path('/opt/daemon/phoenix/phoenix-api.env').read_text().splitlines(),'Fresh read-only base required'
 rows=payload();targets=[pathlib.Path(r['destination']) for r in rows]
 assert not any(x.exists() or x.is_symlink() for x in [STATE,LEGACY,CONFIG,TRANSPORT,UNIT,TIMER,POLICY,*targets]),'Fresh install only; existing provider or consumer refused'
 assert all(shutil.which(name) for name in ['ssh','ssh-keygen','getent','systemctl'])
 cfg=None;transport=None;peers=[]
 if a.configuration:
  cfg=json.loads(protected_file(a.configuration,65536,True).read_text());transport=load_config(a.transport);peers=validate(cfg,transport,a.resolver);protected_file(cfg['root_ca'],1024*1024)
 gid=grp.getgrnam('phoenix-web').gr_gid;STATE.mkdir(mode=0o750);os.chown(STATE,0,gid)
 for row in rows:put(pathlib.Path(row['destination']),(B/row['file']).read_bytes(),0o755 if row['destination'].endswith('assurance') else 0o644)
 if cfg:
  put(CONFIG,(json.dumps(cfg,indent=2)+'\n').encode(),0o600);put(TRANSPORT,(json.dumps(transport,indent=2)+'\n').encode(),0o600)
 put(STATE/'current.json',(json.dumps(unavailable())+'\n').encode(),0o640,gid)
 for dst in [UNIT,TIMER]:put(dst,(B/dst.name).read_bytes(),0o644)
 put(POLICY,dropin(peers).encode(),0o644);LEGACY.symlink_to(STATE/'current.json');run('systemd-analyze','verify',str(UNIT),str(TIMER));run('systemctl','daemon-reload');run('systemctl','start',UNIT.name);run('systemctl','enable','--now',TIMER.name)
 if cfg:
  d=json.loads((STATE/'current.json').read_text());assert d['available'] and d['checks'] and d['application_transport']=='explicit_pinned_ssh'
 print(json.dumps({'installed':True,'configured':bool(cfg),'runtime_sources':len(rows),'new_identity':False,'operational_authority_added':False,'peers':len(peers),'consumer_path_preserved':True}))
if __name__=='__main__':main()
