#!/usr/bin/python3
"""Disable owned jobs/monitor, restore own receiver patch; retain model evidence."""
import pathlib,json,subprocess,os,hashlib,shutil
import setup as s

def main():
 assert os.geteuid()==0;state=json.loads(s.STATE.read_text());assert state['schema']=='daemon.wazuh-anomaly-setup.v1';owner=json.loads((s.BASE/'owner.json').read_text())
 for k in ['observer','retention']:subprocess.run(['systemctl','disable','--now','daemon-wazuh-anomaly-'+k+'.timer'],check=True,capture_output=True);subprocess.run(['systemctl','stop','daemon-wazuh-anomaly-'+k+'.service'],check=True)
 for m in state['models']:
  _,v=s.api('GET','/_plugins/_anomaly_detection/detectors/'+m['id']+'?job=true',credential=owner);d=v['anomaly_detector'];assert d['name']==m['name'] and d.get('user',{}).get('name')==owner['username'],'Owned detector changed; stop'
  if (v.get('anomaly_detector_job') or {}).get('enabled'):s.api('POST','/_plugins/_anomaly_detection/detectors/'+m['id']+'/_stop',credential=owner)
 if state.get('monitor'):
  _,v=s.api('GET','/_plugins/_alerting/monitors/'+state['monitor'],credential=owner);m=v['monitor'];assert m['name']=='daemon-enterprise-anomaly-review';m['enabled']=False;s.api('PUT','/_plugins/_alerting/monitors/'+state['monitor'],m,owner)
 receipt=json.loads((s.BASE/'runtime-install.json').read_text());p=pathlib.Path('/usr/local/bin/daemon-wazuh-observe');assert hashlib.sha256(p.read_bytes()).hexdigest()==receipt['installed_sha256'],'Receiver has subsequent work; rebase rollback';backup=pathlib.Path(receipt['checkpoint'])/'receiver.before';assert backup.is_relative_to('/var/backups/daemon') and backup.is_file();shutil.copy2(backup,p)
 print(json.dumps({'owned_jobs_disabled':True,'receiver_restored':True,'results_credentials_roles_retained':True,'existing_logs_deleted':False}))
if __name__=='__main__':main()
