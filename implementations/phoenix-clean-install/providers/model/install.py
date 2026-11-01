#!/usr/bin/python3
"""Fresh read-only Phoenix model provider; existing deployments refused."""
import grp,hashlib,json,os,pathlib,pwd,shutil,subprocess
ROOT=pathlib.Path(__file__).resolve().parent
EXPECTED={'/usr/local/sbin/daemon-phoenix-cases','/usr/local/sbin/daemon-phoenix-model','/usr/local/sbin/audit_delivery.py','/usr/local/sbin/firewall_evidence.py','/usr/local/sbin/migration_incidents.py','/usr/local/sbin/operations_intelligence.py','/usr/local/sbin/policy_context.py','/usr/local/lib/daemon/hypervisor_backup_view.py'}
def command(*argv):return subprocess.run(argv,check=True,capture_output=True,text=True,timeout=40)
def main():
 assert os.geteuid()==0,'Root provisioning is required'
 env=pathlib.Path('/opt/daemon/phoenix/phoenix-api.env');assert env.is_file() and 'PHOENIX_DEPLOYMENT_MODE=read_only' in env.read_text().splitlines(),'An accepted read-only base is required'
 assert pwd.getpwnam('phoenix-web').pw_uid>0
 units=[pathlib.Path('/etc/systemd/system')/n for n in ['daemon-phoenix-model.service','daemon-phoenix-model.timer']]
 assert not any(p.exists() or p.is_symlink() for p in units),'Fresh installation only'
 assert not pathlib.Path('/var/lib/phoenix-model').exists(),'Existing evidence must not be overwritten'
 rows=json.loads((ROOT/'SOURCE-PROVENANCE.json').read_text())['files'];assert {r['destination'] for r in rows}==EXPECTED
 for r in rows:
  src=ROOT/'payload'/r['destination'].lstrip('/');dst=pathlib.Path(r['destination']);assert src.is_file() and not src.is_symlink() and not dst.exists() and not dst.is_symlink()
  raw=src.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];compile(raw,str(src),'exec')
 try:pwd.getpwnam('phoenix-model');raise AssertionError('Unexpected existing model identity')
 except KeyError:pass
 command('systemd-analyze','verify',str(ROOT/'daemon-phoenix-model.service'),str(ROOT/'daemon-phoenix-model.timer'))
 command('useradd','--system','--no-create-home','--home-dir','/nonexistent','--shell','/usr/sbin/nologin','--gid','phoenix-web','phoenix-model')
 for r in rows:
  dst=pathlib.Path(r['destination']);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'payload'/r['destination'].lstrip('/'),dst);dst.chmod(0o644);os.chown(dst,0,0)
 for dst in units:shutil.copyfile(ROOT/dst.name,dst);dst.chmod(0o644);os.chown(dst,0,0)
 command('systemctl','daemon-reload');command('systemctl','enable','--now','daemon-phoenix-model.timer');command('systemctl','start','daemon-phoenix-model.service')
 print(json.dumps({'installed':True,'source_files':len(rows),'identity':'phoenix-model','web_mode':'read_only','upstream_producers_provisioned':False,'operational_authority_added':False}))
if __name__=='__main__':main()
