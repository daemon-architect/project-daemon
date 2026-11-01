#!/usr/bin/python3
"""Activate a provisioned inventory identity; refuse an existing service policy."""
import argparse,grp,hashlib,json,os,pathlib,pwd,shutil,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),'/opt/daemon/phoenix/api']
from inventory_transport import load_config,ssh_argv,validate_payload
from service_policy import dropin

def run(*argv,timeout=65):return subprocess.run(argv,check=True,capture_output=True,text=True,timeout=timeout)
def main():
 p=argparse.ArgumentParser();p.add_argument('--replace-snapshot-sha256');p.add_argument('--replace-restore-snapshot-sha256');p.add_argument('--unconfigured',action='store_true');a=p.parse_args();assert os.geteuid()==0
 assert pwd.getpwnam('phoenix-web').pw_uid>0
 env=pathlib.Path('/opt/daemon/phoenix/phoenix-api.env');assert 'PHOENIX_DEPLOYMENT_MODE=read_only' in env.read_text().splitlines(),'Accepted read-only base required'
 for name in ['phoenix-inventory.service','phoenix-inventory.timer','phoenix-inventory.service.d/90-dedicated-reader.conf']:assert not (pathlib.Path('/etc/systemd/system')/name).exists(),'Fresh activation only'
 if a.unconfigured:
  assert not pathlib.Path('/etc/daemon/phoenix-inventory/transport.json').exists(),'Unconfigured mode must not bypass configured identity validation'
  try:pwd.getpwnam('phoenix-inventory');raise AssertionError('Unexpected existing inventory account')
  except KeyError:pass
  run('useradd','--system','--user-group','--no-create-home','--home-dir','/nonexistent','--shell','/usr/sbin/nologin','phoenix-inventory')
 account=pwd.getpwnam('phoenix-inventory');assert account.pw_uid>0
 state=pathlib.Path('/var/lib/phoenix-inventory');state.mkdir(mode=0o750,exist_ok=True);state.chmod(0o750);os.chown(state,account.pw_uid,grp.getgrnam('phoenix-web').gr_gid)
 cfg=load_config() if not a.unconfigured else None;units=pathlib.Path('/etc/systemd/system');unit=units/'phoenix-inventory.service';timer=units/'phoenix-inventory.timer';policy=units/'phoenix-inventory.service.d/90-dedicated-reader.conf';legacy=pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json');output=pathlib.Path('/var/lib/phoenix-inventory/current.json')
 assert not unit.exists() and not timer.exists() and not policy.exists(),'Fresh service activation only; existing production unit refused'
 assert not legacy.is_symlink(),'Existing consumer symlink requires a reviewed migration'
 if legacy.exists():
  assert a.replace_snapshot_sha256 and hashlib.sha256(legacy.read_bytes()).hexdigest()==a.replace_snapshot_sha256,'Existing inventory requires an exact reviewed checkpoint'
  checkpoint=pathlib.Path('/var/backups/daemon')/('inventory-pre-activation-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700);shutil.copy2(legacy,checkpoint/'inventory.json')
 else:assert not a.replace_snapshot_sha256
 recovery_link=pathlib.Path('/opt/daemon/state/phoenix/restore-assurance-current.json');recovery=state/'restore-assurance.json'
 assert not recovery_link.is_symlink(),'Existing recovery consumer requires a reviewed migration'
 if recovery_link.exists():
  assert a.replace_restore_snapshot_sha256 and hashlib.sha256(recovery_link.read_bytes()).hexdigest()==a.replace_restore_snapshot_sha256,'Existing recovery snapshot needs an exact checkpoint'
  cp=pathlib.Path('/var/backups/daemon')/('restore-provider-pre-activation-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);shutil.copy2(recovery_link,cp/'restore-assurance.json')
 else:assert not a.replace_restore_snapshot_sha256
 if recovery.exists():raise AssertionError('Unexpected existing recovery output')
 recovery.write_text(json.dumps({'schema_version':1,'available':False,'state':'unavailable','profiles':[],'producer':'restricted_inventory_rpc','refresh_seconds':60,'max_age_seconds':180,'error':'Inventory provider is not configured.'})+'\n');recovery.chmod(0o640);os.chown(recovery,account.pw_uid,grp.getgrnam('phoenix-web').gr_gid)
 pending=recovery_link.with_name(recovery_link.name+'.inventory-link-pending');assert not pending.exists();pending.symlink_to(recovery);os.replace(pending,recovery_link)
 gid=grp.getgrnam('phoenix-web').gr_gid
 # Preflight the exact remote contract as the service identity, never an ambient root key.
 probe="import sys,json,subprocess;sys.path.insert(0,'/opt/daemon/phoenix/api');from inventory_transport import load_config,ssh_argv,validate_payload;c=load_config();q=subprocess.run(ssh_argv(c),check=True,capture_output=True,text=True,timeout=45);d=validate_payload(json.loads(q.stdout),c);print(json.dumps({'contract':d['transport_contract'],'guests':len(d['guests'])}))"
 if cfg:
  r=json.loads(run('runuser','-u','phoenix-inventory','--','python3','-B','-c',probe).stdout);assert r['contract']==1
 if legacy.exists() and not output.exists():shutil.copyfile(legacy,output);os.chown(output,account.pw_uid,gid);output.chmod(0o640)
 if not output.exists():
  output.write_text(json.dumps({'error':'The configured collector has not yet published an observation.'})+'\n');output.chmod(0o640);os.chown(output,account.pw_uid,gid)
 for name in [unit,timer]:shutil.copyfile(ROOT/name.name,name);name.chmod(0o644)
 policy.parent.mkdir(mode=0o755,exist_ok=True);policy.write_text(dropin(cfg['host'] if cfg else None));policy.chmod(0o644)
 pending=legacy.with_name(legacy.name+'.inventory-link-pending');assert not pending.exists();pending.symlink_to(output);os.replace(pending,legacy)
 run('systemd-analyze','verify',str(unit),str(timer));run('systemctl','daemon-reload');run('systemctl','start','phoenix-inventory.service');run('systemctl','enable','--now','phoenix-inventory.timer')
 d=json.loads(output.read_text())
 if cfg:assert d.get('status')=='current' and not d.get('error')
 for secret in ['/etc/daemon/phoenix-inventory/transport.json','/var/lib/phoenix-inventory/private/id_ed25519']:assert subprocess.run(['runuser','-u','phoenix-web','--','test','-r',secret],capture_output=True).returncode!=0
 print(json.dumps({'installed':True,'identity':'phoenix-inventory','current':bool(cfg),'guest_count':len(d.get('guests',[])),'configured':bool(cfg),'operational_authority_added':False,'consumer_path_preserved':True,'web_cannot_read_identity':True}))
if __name__=='__main__':main()
