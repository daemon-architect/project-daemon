#!/usr/bin/python3
"""Activate only the exact fresh staged functional provider and explicit peers."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,time
import install as kit
from functional_transport import load_config,protected_file
from policy import validate,dropin

def main():
 p=argparse.ArgumentParser();p.add_argument('--configuration',required=True,type=pathlib.Path);p.add_argument('--transport',required=True,type=pathlib.Path);p.add_argument('--resolver',action='append',required=True);a=p.parse_args();assert os.geteuid()==0;rows=kit.payload();assert all(pathlib.Path(r['destination']).read_bytes()==(kit.B/r['file']).read_bytes() for r in rows);assert kit.UNIT.read_bytes()==(kit.B/kit.UNIT.name).read_bytes();assert kit.POLICY.read_text()==dropin([]) and not kit.CONFIG.exists() and not kit.TRANSPORT.exists();assert kit.LEGACY.is_symlink() and kit.LEGACY.resolve()==kit.STATE/'current.json';old=(kit.STATE/'current.json').read_bytes();oldvalue=json.loads(old);assert oldvalue['available'] is False and not oldvalue.get('observed_at');cfg=json.loads(protected_file(a.configuration,65536,True).read_text());transport=load_config(a.transport);peers=validate(cfg,transport,a.resolver);protected_file(cfg['root_ca'],1024*1024)
 from upgrade_existing import replace,idle
 kit.run('systemctl','stop',kit.TIMER.name);idle(kit.UNIT.name);cp=pathlib.Path('/var/backups/daemon')/('functional-activation-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 try:
  kit.put(kit.CONFIG,(json.dumps(cfg,indent=2)+'\n').encode(),0o600);kit.put(kit.TRANSPORT,(json.dumps(transport,indent=2)+'\n').encode(),0o600);replace(kit.POLICY,dropin(peers).encode(),0o644);kit.run('systemctl','daemon-reload');at=time.time();kit.run('systemctl','start',kit.UNIT.name);d=json.loads((kit.STATE/'current.json').read_text());assert d['available'] is True and d['observed_at']>=at and d['checks'] and d['application_transport']=='explicit_pinned_ssh';kit.run('systemctl','start',kit.TIMER.name)
 except Exception:
  idle(kit.UNIT.name)
  for path in [kit.CONFIG,kit.TRANSPORT]:
   if path.exists():path.rename(cp/path.name)
  replace(kit.POLICY,dropin([]).encode(),0o644);replace(kit.STATE/'current.json',old,0o640,(kit.STATE/'current.json').stat().st_gid);kit.run('systemctl','daemon-reload');kit.run('systemctl','start',kit.TIMER.name);raise
 print(json.dumps({'activated':True,'observed_at':d['observed_at'],'state':d['state'],'checks':len(d['checks']),'peers':len(peers),'operational_authority_added':False,'health_not_inferred_from_activation':True}))
if __name__=='__main__':main()
