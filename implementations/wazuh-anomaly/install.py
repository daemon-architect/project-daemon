#!/usr/bin/python3
"""Install this component on an already-provisioned supported Wazuh indexer."""
import pathlib,subprocess,json,os,sys,fcntl
from policy import specs
ROOT=pathlib.Path(__file__).resolve().parent
BASE=pathlib.Path('/usr/local/libexec/daemon-wazuh-anomaly')

def main():
 assert os.geteuid()==0;os.umask(0o077);scope=json.load(sys.stdin);assert set(scope)=={'agent_ids'};specs(scope['agent_ids'])
 assert not BASE.exists() and not pathlib.Path('/etc/daemon/wazuh-anomaly/setup-state.json').exists(),'Existing owned setup: stop and inspect; use the guarded resume only for partial setup'
 assert pathlib.Path('/usr/local/bin/daemon-wazuh-observe').is_file(),'Existing restricted health receiver is a prerequisite'
 assert all(pathlib.Path('/etc/wazuh-indexer/certs/'+n).is_file() for n in ['root-ca.pem','admin.pem','admin-key.pem'])
 services=['wazuh-manager','wazuh-indexer','wazuh-dashboard'];before={s:subprocess.check_output(['systemctl','show',s,'-p','MainPID','--value'],text=True).strip() for s in services};assert all(int(p)>0 for p in before.values())
 with open('/run/daemon-wazuh-anomaly-install.lock','w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);BASE.mkdir(mode=0o755)
  for n in ['policy.py','setup.py','resume_setup.py','observe.py','retention.py','integrate_receiver.py','acceptance.py']:
   s=(ROOT/n).read_text();compile(s,n,'exec');p=BASE/n;p.write_text(s);p.chmod(0o644)
  q=subprocess.run([sys.executable,str(BASE/'setup.py')],input=json.dumps(scope),capture_output=True,text=True,timeout=240)
  assert q.returncode==0,'Setup incomplete; inspect protected setup-state and native logs; do not rerun blindly'
  state=json.loads(pathlib.Path('/etc/daemon/wazuh-anomaly/setup-state.json').read_text());assert state['complete']
  cfg={'scope_count':len(state['agent_ids']),'monitor':state['monitor'],'models':[{'id':m['id'],'name':m['name'],'result_index':m['result_index'],'features':[{'id':f.get('feature_id'),'name':f['feature_name']} for f in m['definition'].get('feature_attributes',[])]} for m in state['models']]};p=BASE/'models.json';p.write_text(json.dumps(cfg,indent=2));p.chmod(0o644)
  for kind in ['observer','retention']:
   for ext in ['service','timer']:
    p=pathlib.Path('/etc/systemd/system')/('daemon-wazuh-anomaly-'+kind+'.'+ext);assert not p.exists();p.write_text((ROOT/(kind+'.'+ext)).read_text());p.chmod(0o644)
  subprocess.run(['systemctl','daemon-reload'],check=True)
  subprocess.run(['systemd-analyze','verify',*[str(pathlib.Path('/etc/systemd/system')/('daemon-wazuh-anomaly-'+k+'.service')) for k in ['observer','retention']]],check=True,capture_output=True)
  sys.path.insert(0,str(BASE));from integrate_receiver import integrate
  receipt=integrate();p=pathlib.Path('/etc/daemon/wazuh-anomaly/runtime-install.json');p.write_text(json.dumps(receipt));p.chmod(0o600)
  subprocess.run(['systemctl','enable','--now','daemon-wazuh-anomaly-observer.timer','daemon-wazuh-anomaly-retention.timer'],check=True,capture_output=True)
  for k in ['observer','retention']:subprocess.run(['systemctl','start','daemon-wazuh-anomaly-'+k+'.service'],check=True,timeout=120)
  assert all(subprocess.check_output(['systemctl','show',s,'-p','MainPID','--value'],text=True).strip()==pid for s,pid in before.items())
 print(json.dumps({'installed':True,'scope_count':len(scope['agent_ids']),'core_services_restarted':False,'credentials_printed':False}))
if __name__=='__main__':main()
