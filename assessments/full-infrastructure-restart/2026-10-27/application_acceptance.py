#!/usr/bin/python3
"""Read-only post-boot service probes; publish bounded receipts, never raw stderr or secrets."""
import json,pathlib,subprocess,sys,shlex,socket,time,os,datetime,urllib.request
PROBE='''import json,sys,subprocess,urllib.request,pathlib
v=json.load(sys.stdin)
r={n:subprocess.run(['systemctl','is-active',n],capture_output=True,text=True,timeout=10).stdout.strip()=='active' for n in v['units']}
out={'services':r,'ok':all(r.values()),'kernel':subprocess.check_output(['uname','-r'],text=True).strip(),'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
if v.get('plex'):
 try:out['plex_identity_http']=urllib.request.urlopen('http://127.0.0.1:32400/identity',timeout=8).status
 except Exception:out['plex_identity_http']=None
 out['ok']=out['ok'] and out['plex_identity_http']==200
if v.get('docker'):
 p=subprocess.run(['docker','ps','--format','{{.Status}}'],capture_output=True,text=True,timeout=15)
 rows=p.stdout.splitlines();out['running_containers']=len(rows);out['unhealthy_containers']=sum('unhealthy' in x for x in rows);out['ok']=out['ok'] and p.returncode==0 and bool(rows) and not out['unhealthy_containers']
print(json.dumps(out))
'''
def remote(address,code,data=None):
 cmd=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=6','root@'+address,'python3 -c '+shlex.quote(code)]
 p=subprocess.run(cmd,input=json.dumps(data or {}),capture_output=True,text=True,timeout=45)
 if p.returncode:raise RuntimeError('Probe unavailable')
 return json.loads(p.stdout)
GUEST_PROBE="""import json,sys,subprocess
v=json.load(sys.stdin);r=subprocess.run(['qm','guest','exec',str(v['vmid']),'--timeout','30','--pass-stdin','1','--','python3','-c',v['code']],input=json.dumps(v['data']),capture_output=True,text=True,timeout=40)
assert r.returncode==0,'Guest probe unavailable';d=json.loads(r.stdout);assert d.get('exitcode')==0 and d.get('exited') and not d.get('out-truncated'),'Guest probe failed';print(d['out-data'])
"""
def fixed_result(value,units,now):
 valid=(value.get('available') is True and isinstance(value.get('issues'),list)
        and 0 <= now-float(value.get('observed_at',0)) <= 120 and value.get('service_count',0)>=len(units))
 issues=value.get('issues',[])
 services={unit:valid and not any(x.get('kind')=='service' and x.get('unit')==unit for x in issues) for unit in units}
 return {'ok':valid and all(services.values()),'services':services,'scope':'Existing fixed read-only autonomy probe; required service state only, not authenticated use or ingestion'}

def fixed_probe(units):
 targets=json.loads(pathlib.Path('/etc/daemon/autonomy-targets.json').read_text())
 matches=[x for x in targets if x.get('forced_probe') and set(units)<=set(x.get('services',[]))]
 if len(matches)!=1:raise RuntimeError('Registered restricted probe unavailable')
 target=matches[0]
 args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','-o','UserKnownHostsFile='+target['known_hosts'],'-i',target['identity_file'],'root@'+target['address'],'autonomy-probe']
 p=subprocess.run(args,capture_output=True,text=True,timeout=50)
 if p.returncode or len(p.stdout)>1000000:raise RuntimeError('Restricted probe unavailable')
 return fixed_result(json.loads(p.stdout),units,time.time())

def cycle(cfg):
 host=remote(cfg['forge'],"import pathlib,json;print(pathlib.Path('/var/lib/daemon/environment-restart-20261027/host-status.json').read_text())")
 results={}
 for role,v in cfg['targets'].items():
  try:
   if v.get('forced_probe'):
    results[role]=fixed_probe(v['units'])
   elif v.get('vmid'):
    results[role]=remote(cfg['forge'],GUEST_PROBE,{'vmid':v['vmid'],'code':PROBE,'data':v})
   elif v.get('tcp'):
    with socket.create_connection((v['address'],v['tcp']),timeout=5):pass
    results[role]={'ok':True,'scope':'TCP listener only; application and ingest not verified'}
   elif role=='phoenix':
    p=subprocess.run(['python3','-c',PROBE],input=json.dumps(v),capture_output=True,text=True,timeout=45);results[role]=json.loads(p.stdout)
   else:results[role]=remote(v['address'],PROBE,v)
  except Exception:results[role]={'ok':False,'error':'Probe unavailable or timed out'}
 good=host.get('state')=='BOOT_INFRASTRUCTURE_PASS' and all(x['ok'] for x in results.values())
 return {'state':'PASS_BOUNDED_SERVICE_ACCEPTANCE' if good else 'WAITING_FOR_SERVICE_READINESS','forge_state':host.get('state'),'checks':results,'scope':'Boot, required service states, Plex identity HTTP, container health and selected TCP listeners. No playback, authenticated UI, restore, or end-to-end detection pipeline test.'}
REQUIRED_STAGES={'CERBERUS_BOOT_VERIFIED','RELAYX_BOOT_VERIFIED','ARRAKIS_BOOT_VERIFIED','CALADAN_BOOT_VERIFIED','FORGE02_BOOT_VERIFIED'}
original_cycle=cycle

def acceptance(cfg):
 out=original_cycle(cfg)
 proof=json.loads(pathlib.Path(cfg['proof']).read_text())
 stages={x['stage'] for x in proof.get('stages',[])}
 out['prior_infrastructure_boot_checks']={name:name in stages for name in sorted(REQUIRED_STAGES)}
 age=time.time()-float(proof['observed_at'])
 out['coordinator_proof_current']=0 <= age <= 4*3600 and proof['stage']=='FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING'
 cluster=remote(cfg['forge'],cfg['cluster_probe'])
 out['cluster']=cluster
 out['media_kernel_activation']={role:out['checks'].get(role,{}).get('kernel')==version for role,version in cfg['expected_kernels'].items()}
 fresh={}
 for name in cfg['freshness_files']:
  try:
   value=json.loads((pathlib.Path('/opt/daemon/state/phoenix')/name).read_text());stamp=value.get('observed_at')
   if isinstance(stamp,str):stamp=datetime.datetime.fromisoformat(stamp.replace('Z','+00:00')).timestamp()
   age=time.time()-float(stamp);fresh[name]={'fresh':value.get('available') is True and 0 <= age <= 600,'age_seconds':round(age),'state':value.get('state'),'available':value.get('available')}
  except Exception:fresh[name]={'fresh':False,'reason':'Evidence unavailable or invalid'}
 out['telemetry_freshness']=fresh
 https={}
 for role,url in cfg.get('https_checks',{}).items():
  try:
   with urllib.request.urlopen(url,timeout=10) as response:https[role]={'ok':response.status==200,'status':response.status,'trusted':True}
  except Exception as error:https[role]={'ok':False,'error_type':type(error).__name__}
 out['trusted_https']=https
 good=(out['state']=='PASS_BOUNDED_SERVICE_ACCEPTANCE' and out['coordinator_proof_current']
       and all(out['prior_infrastructure_boot_checks'].values()) and cluster.get('ok')
       and all(out['media_kernel_activation'].values()) and all(x['fresh'] for x in fresh.values())
       and all(x['ok'] for x in https.values()))
 out['state']='PASS_BOUNDED_SERVICE_ACCEPTANCE' if good else 'WAITING_FOR_SERVICE_READINESS'
 out['reboot_performed']=out.get('forge_state')=='BOOT_INFRASTRUCTURE_PASS' and all(out['prior_infrastructure_boot_checks'].values()) and out['coordinator_proof_current']
 out['scope']='Trusted Phoenix/CA HTTPS and DNS; changed boot evidence for six managed physical systems; original running guests; NAS pools/unlock before consumer restoration; current cluster quorum, required mounts, service states, Plex identity HTTP, Security Onion container health, installed media-kernel activation and fresh telemetry. Wazuh manager/indexer/dashboard service states use the existing restricted SSH probe; Git SSH service uses the trusted guest agent in addition to TCP listeners; authenticated use and ingestion are not established. No client playback, external WireGuard client, backup restore or full security/detection acceptance. Existing integrity/capture findings remain separate.'
 return out

def publish(out,cfg):
 out['observed_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
 p=pathlib.Path(cfg['receipt']);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(out,indent=2));tmp.chmod(0o644);tmp.replace(p)
 private=pathlib.Path(cfg['result']);tmp=private.with_suffix('.tmp');tmp.write_text(json.dumps(out,indent=2));tmp.chmod(0o600);tmp.replace(private)

def record_final(out,cfg):
 # Use the existing record API as its owning account; never write its DB directly.
 title=cfg['task_title'];state='completed' if out['state']=='PASS_BOUNDED_SERVICE_ACCEPTANCE' else 'in_progress'
 notes='08:15 Eastern managed-infrastructure restart: '+out['state']+'. '+out['scope']+' See Operate / Security Improvements for the dated acceptance receipt. No firmware, password, routing or VLAN changes.'
 worker="""import json,sys
sys.path.insert(0,'/opt/daemon/phoenix/api');import reminders
v=json.load(sys.stdin);matches=[x for x in reminders.read()['items'] if x.get('title')==v['title']];assert len(matches)==1
old=matches[0];reminders.submit({'action':'update','id':old['id'],'title':v['title'],'notes':v['notes'],'status':v['status'],'priority':'high','due_at':old.get('due_at') or '', 'expected_updated_at':old['updated_at']})
"""
 p=subprocess.run(['runuser','-u','phoenix-web','--','python3','-c',worker],input=json.dumps({'title':title,'notes':notes,'status':state}),capture_output=True,text=True,timeout=40)
 if p.returncode:raise RuntimeError('Final task update failed')
 project=pathlib.Path('/opt/daemon/docs/project-daemon/PROJECT-DAEMON-ENTERPRISE-RECORD.md');marker='### E-FULL-REBOOT-ACCEPTANCE-20261027-'+out['state']
 if marker not in project.read_text():
  with project.open('a') as stream:stream.write('\n\n'+marker+'\n\n'+notes+'\n')
 summary=pathlib.Path(cfg['phoenix_summary'])
 if summary.is_file():
  st=summary.stat();d=json.loads(summary.read_text());marker='### Full infrastructure restart — October 27'
  text='\n\n'+marker+'\n\n'+notes+'\n'
  # Replace only our own trailing section, preserving all earlier records.
  document=d.get('document','');start=document.find('\n\n'+marker)
  if start>=0:
   end=document.find('\n### ',start+len(marker)+4)
   document=document[:start]+(document[end:] if end>=0 else '')
  d['document']=document+text;d['updated_at']=out['observed_at']
  tmp=summary.with_suffix('.reboot.tmp');tmp.write_text(json.dumps(d,indent=2));os.chown(tmp,st.st_uid,st.st_gid);tmp.chmod(st.st_mode&0o777);tmp.replace(summary)

def main():
 os.umask(0o077);cfg=json.loads(pathlib.Path(sys.argv[1]).read_text());deadline=time.monotonic()+1500;out={}
 if pathlib.Path(cfg['completed']).exists():return
 proof=pathlib.Path(cfg['proof'])
 if not proof.exists() or json.loads(proof.read_text()).get('stage')!='FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING':return
 while time.monotonic()<deadline:
  if json.loads(proof.read_text()).get('stage')!='FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING':return
  try:out=acceptance(cfg)
  except Exception as error:out={'state':'WAITING_FOR_REBOOT_EVIDENCE','checks':{},'error_type':type(error).__name__,'reboot_performed':False}
  publish(out,cfg)
  if out['state']=='PASS_BOUNDED_SERVICE_ACCEPTANCE':
   record_final(out,cfg);pathlib.Path(cfg['completed']).touch(mode=0o600)
   subprocess.run(['systemctl','--no-block','disable','--now','daemon-full-environment-service-verify-20261027.timer'],capture_output=True,check=True,timeout=30);return
  time.sleep(30)
 out['state']='SERVICE_ACCEPTANCE_DEADLINE_EXCEEDED';publish(out,cfg);record_final(out,cfg);raise SystemExit(1)
if __name__=='__main__':main()
