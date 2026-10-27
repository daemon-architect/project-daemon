#!/usr/bin/python3
"""Restore only this aborted exercise's originally enabled schedules; never reboot."""
import json,pathlib,re,time,os,subprocess
B=pathlib.Path(__file__).parent
ROOT=pathlib.Path('/home/operator/daemon-ops')
ALLOWED={
 'forge':{'daemon-critical-backup-replica.timer','daemon-media-backup-replica.timer','pve-daily-update.timer'},
 'forge02':{'pve-daily-update.timer'},
 'ctrl':{'daemon-event-journal-archive.timer','daemon-archive-lifecycle.timer','daemon-internet-update-control.timer','daemon-plex-backup.timer','daemon-media-backup.timer','daemon-arrakis-config-backup.timer','daemon-enterprise-update-cycle.timer','daemon-forge01-config-backup.timer','daemon-forge02-config-backup.timer','daemon-quorum01-config-backup.timer','daemon-threadfin-update.timer','daemon-hypervisor-updates.timer'}}
FULL_HEALTH_REQUIRED={'daemon-internet-update-control.timer','daemon-enterprise-update-cycle.timer','daemon-threadfin-update.timer','daemon-hypervisor-updates.timer','daemon-forge02-config-backup.timer'}

def choose(host,units,*,quorate,pools_ready,mounts_ready,full_health):
 if host not in ALLOWED or not isinstance(units,list) or not set(units)<=ALLOWED[host]:raise ValueError('Unexpected checkpoint schedule')
 if not (quorate and pools_ready and mounts_ready):return [],list(units)
 if host=='forge02' and not full_health:return [],list(units)
 return ([u for u in units if full_health or u not in FULL_HEALTH_REQUIRED],
         [u for u in units if not full_health and u in FULL_HEALTH_REQUIRED])

INSPECT=r'''import pathlib,subprocess,json,re
b=pathlib.Path('/var/lib/daemon/environment-restart-20261027');p=b/'schedules.json';units=json.loads(p.read_text()) if p.exists() else []
print(json.dumps({'checkpoint_exists':p.exists(),'units':units}))'''
CLUSTER=r'''import pathlib,subprocess,json,re
s=subprocess.check_output(['pvecm','status'],text=True);rows=json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--type','node','--output-format','json'],text=True));guests=json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'],text=True))
b=pathlib.Path('/var/lib/daemon/environment-restart-20261027');p=b/'forge.json';mounts=json.loads(p.read_text())['mounts'];ready=True
for m in mounts:
 r=subprocess.run(['findmnt','-rn','-M',m['target'],'-o','SOURCE'],capture_output=True,text=True,timeout=10);ready=ready and r.returncode==0 and r.stdout.strip()==m['source']
print(json.dumps({'quorate':bool(re.search(r'^Quorate:\s+Yes$',s,re.M)),'three_votes':bool(re.search(r'^Total votes:\s+3$',s,re.M)),'both_nodes_online':len(rows)==2 and all(x.get('status')=='online' for x in rows),'mounts_match_checkpoint':bool(mounts) and ready,'running_guests':sorted(x['vmid'] for x in guests if x.get('status')=='running')}))'''
START=r'''import json,sys,subprocess
v=json.load(sys.stdin);out=[]
for unit in v['units']:
 fields=subprocess.check_output(['systemctl','show',unit,'-p','ActiveState','-p','UnitFileState'],text=True);d=dict(x.split('=',1) for x in fields.splitlines() if '=' in x)
 if d.get('UnitFileState')!='enabled':out.append({'unit':unit,'state':'policy_hold_disabled'});continue
 if d.get('ActiveState')!='active':subprocess.run(['systemctl','start',unit],capture_output=True,check=True,timeout=30)
 state=subprocess.check_output(['systemctl','is-active',unit],text=True).strip();out.append({'unit':unit,'state':'active' if state=='active' else 'not_active'})
print(json.dumps({'units':out}))'''

def main():
 if (B/'temporary-switch-recovery-active').exists():return
 if (B/'automation-recovery-complete').exists():return
 checkpoint=B/'current.json'
 if not checkpoint.is_file():return
 current=json.loads(checkpoint.read_text())
 if current.get('stage') not in ['STOP_REQUIRES_REVIEW','REBOOT_ABORTED_CONSUMERS_RESTORED']:return
 import sys,importlib.util
 sys.path.insert(0,str(ROOT));import tls_logging as t
 t.HOSTS['forge02']=os.environ['DAEMON_FORGE02_MANAGEMENT_ADDRESS']
 spec=importlib.util.spec_from_file_location('restart_helpers',ROOT/'environment-restart-20261020/restart_nas.py');nas=importlib.util.module_from_spec(spec);spec.loader.exec_module(nas)
 os.umask(0o077)
 cluster=t.host('forge',CLUSTER,timeout=60)
 expected={100,501,521,522,523,525,529,531,532,540,541}
 assert set(cluster['running_guests'])==expected,'Guest inventory changed; review recovery'
 pools={}
 for name in ['arrakis','caladan']:
  h=nas.nas(name,nas.HEALTH if name=='arrakis' else nas.CAL_HEALTH,timeout=60)
  pools[name]=h['pools_online'] and h['locked_count']==0
 full=cluster['quorate'] and cluster['three_votes'] and cluster['both_nodes_online']
 if full:
  health=t.host('forge02',"import subprocess,json;units=['pveproxy','pvedaemon','pve-cluster','corosync','corosync-qdevice'];ok=all(subprocess.run(['systemctl','is-active','--quiet',x]).returncode==0 for x in units);p=subprocess.run(['dpkg','--audit'],capture_output=True,text=True);q=subprocess.run(['sshd','-t'],capture_output=True);print(json.dumps({'ready':ok and p.returncode==0 and not p.stdout.strip() and q.returncode==0}))",timeout=40)
  full=bool(health.get('ready'))
 ready=cluster['quorate'] and all(pools.values()) and cluster['mounts_match_checkpoint']
 result={'observed_at':time.time(),'state':('restoring' if full else 'waiting_for_forge02') if ready else 'dependency_hold','cluster_quorate':cluster['quorate'],'full_cluster_health':full,'nas_ready':all(pools.values()),'mounts_match_checkpoint':cluster['mounts_match_checkpoint'],'hosts':{},'reboots_performed':False,'scope':'Restore only originally enabled schedules from the stopped October 27 exercise. Software installation and the offline host configuration backup stay held until both nodes and three votes return. No credential, network policy, quorum configuration or guest power changes.'}
 def persist():
  p=B/'automation-recovery.json';q=p.with_suffix('.tmp');q.write_text(json.dumps(result,indent=2));q.chmod(0o600)
  with q.open('rb') as stream:os.fsync(stream.fileno())
  q.replace(p)
 persist()
 for host in ['forge','ctrl','forge02']:
  if host=='forge02' and not full:
   result['hosts'][host]={'pending_host_return':True};continue
  data=t.host(host,INSPECT,timeout=30);assert data['checkpoint_exists'],'Original schedule checkpoint missing'
  resume,held=choose(host,data['units'],quorate=cluster['quorate'],pools_ready=all(pools.values()),mounts_ready=cluster['mounts_match_checkpoint'],full_health=full)
  result['hosts'][host]={'planned_resume':resume,'held':held,'stage':'before_schedule_start'};persist()
  restored=t.host(host,START,{'units':resume},timeout=120)['units'] if resume else []
  result['hosts'][host]={'resumed':restored,'held':held,'stage':'verified'};persist()
 good=full and all(not x.get('held') and all(u['state']=='active' for u in x.get('resumed',[])) for x in result['hosts'].values())
 if good:result['state']='original_schedules_restored_reboot_acceptance_still_incomplete'
 persist()
 t.host('ctrl',r'''import pathlib,json,sys
v=json.load(sys.stdin);p=pathlib.Path('/opt/daemon/state/phoenix/environment-restart-recovery-current.json');q=p.with_suffix('.tmp');q.write_text(json.dumps(v));q.chmod(0o644);q.replace(p);print(json.dumps({'recorded':True}))''',result,timeout=30)
 if good:
  t.host('ctrl',r'''import pathlib,json,subprocess,datetime
now=datetime.datetime.now(datetime.timezone.utc).isoformat();note='Forge-02 management, core PVE readiness and all three quorum votes have returned. Original schedules restored. No additional reboot was performed. Forge-01 and its remaining guests still require the original controlled restart and independent acceptance. The cause of the management interruption and persistence through another boot have not been established.'
worker="""import sys,json
sys.path.insert(0,'/opt/daemon/phoenix/api');import reminders
v=json.load(sys.stdin)
for old in reminders.read()['items']:
 if old.get('title') not in ['08:15 full infrastructure restart and post-boot verification — October 27','Forge-02: restore management after reboot']:continue
 status='completed' if old['title'].startswith('Forge-02:') else 'in_progress'
 reminders.submit({'action':'update','id':old['id'],'title':old['title'],'notes':v['note'],'status':status,'priority':old.get('priority','high'),'due_at':old.get('due_at') or '', 'expected_updated_at':old['updated_at']})
"""
r=subprocess.run(['runuser','-u','phoenix-web','--','python3','-c',worker],input=json.dumps({'note':note}),capture_output=True,text=True,timeout=40);assert r.returncode==0,'Return record update failed'
p=pathlib.Path('/opt/daemon/state/phoenix/environment-restart-current.json');q=p.with_suffix('.tmp');q.write_text(json.dumps({'state':'PARTIAL_RESTART_FORGE01_ACCEPTANCE_PENDING','observed_at':now,'scope':note,'full_reboot_accepted':False,'completion':False}));q.chmod(0o644);q.replace(p)
project=pathlib.Path('/opt/daemon/docs/project-daemon/PROJECT-DAEMON-ENTERPRISE-RECORD.md');marker='### E-FORGE02-MANAGEMENT-RETURN-20261027'
if marker not in project.read_text():
 with project.open('a') as stream:stream.write('\n\n'+marker+'\n\n'+now+' '+note+'\n')
print(json.dumps({'return_record_updated':True,'full_reboot_accepted':False}))''',timeout=60)
  (B/'automation-recovery-complete').touch(mode=0o600)
  # PID 1 stops only the trigger; do not stop this running recovery worker.
 print(json.dumps({'state':result['state'],'resumed_schedules':sum(len(x.get('resumed',[])) for x in result['hosts'].values()),'held_schedules':sum(len(x.get('held',[])) for x in result['hosts'].values()),'reboot_performed':False}))
if __name__=='__main__':
 try:main()
 except Exception as error:
  print(json.dumps({'state':'dependency_or_restore_check_failed','error_type':type(error).__name__,'scope':'Recovery held; inspect the last durable per-host receipt. No reboot, credential or quorum-policy change.'}));raise SystemExit(1)
