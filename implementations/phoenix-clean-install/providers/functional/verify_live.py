#!/usr/bin/python3
"""Read-only acceptance of later real functional observations and their consumers."""
import argparse,grp,hashlib,json,os,pathlib,stat,subprocess,time
import install as kit
from functional_transport import load_config
from policy import validate,dropin

def verify(not_before):
 assert os.geteuid()==0 and 0<not_before<time.time();rows=kit.payload()
 for r in rows:
  p=pathlib.Path(r['destination']);st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022 and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 assert kit.UNIT.read_bytes()==(kit.B/kit.UNIT.name).read_bytes() and kit.TIMER.read_bytes()==(kit.B/kit.TIMER.name).read_bytes()
 cfg=json.loads(kit.CONFIG.read_text());transport=load_config();resolvers=[x.split()[1] for x in pathlib.Path('/etc/resolv.conf').read_text().splitlines() if x.startswith('nameserver ')];peers=validate(cfg,transport,resolvers);assert kit.POLICY.read_text()==dropin(peers)
 assert kit.LEGACY.is_symlink() and kit.LEGACY.lstat().st_uid==0 and kit.LEGACY.resolve()==kit.STATE/'current.json';value=json.loads(kit.LEGACY.read_text());now=time.time();assert value['observed_at']>not_before and 0<=now-value['observed_at']<360 and value['available'] is True and value['state']=='healthy' and value['application_transport']=='explicit_pinned_ssh';expected={*('dns-'+x['id'] for x in cfg['dns']),*('https-'+x['id'] for x in cfg['https']),*('so-'+x.lower() for x in cfg['delivery_hosts']),'wazuh-agents','wazuh-index','seerr','sonarr','radarr','prowlarr','plex','sabnzbd'};assert len(value['checks'])==len(expected) and {x['id'] for x in value['checks']}==expected and all(x['state']=='pass' for x in value['checks'])
 st=kit.LEGACY.stat();assert st.st_uid==0 and st.st_gid==grp.getgrnam('phoenix-web').gr_gid and st.st_mode&0o777==0o640
 assert subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(kit.LEGACY)],capture_output=True).returncode==0
 for name in [kit.CONFIG,kit.TRANSPORT,pathlib.Path(transport['identity_file'])]:assert subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(name)],capture_output=True).returncode!=0
 properties=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','show',kit.UNIT.name,'-p','User','-p','Group','-p','ReadWritePaths','-p','CapabilityBoundingSet','-p','Result','-p','ExecMainStatus'],text=True).splitlines());assert properties['User']=='root' and properties['Group']=='phoenix-web' and properties['ReadWritePaths']=='/var/lib/phoenix-functional' and not properties['CapabilityBoundingSet'] and properties['Result']=='success' and properties['ExecMainStatus']=='0';assert subprocess.check_output(['systemctl','is-enabled',kit.TIMER.name],text=True).strip()=='enabled' and subprocess.check_output(['systemctl','is-active',kit.TIMER.name],text=True).strip()=='active'
 guard=json.loads(pathlib.Path('/opt/daemon/state/phoenix/coverage-freshness-current.json').read_text());row=next(x for x in guard['checks'] if x['name']=='functional');assert guard['observed_at']>not_before and 0<=now-guard['observed_at']<180 and row['unit']=='daemon-functional-assurance' and row['state']=='healthy' and row['max_age_seconds']==360
 return {'observed_at':time.time(),'passed':True,'functional_observed_at':value['observed_at'],'checks':len(expected),'all_checks_passed':True,'cohort_matches_configuration':True,'later_natural_cycle':True,'explicit_pinned_ssh':True,'protected_inputs_unreadable_by_web':True,'root_owned_consumer_and_output':True,'dedicated_state_directory_only':True,'capabilities_empty':True,'native_timer_enabled_and_active':True,'independent_guardian_healthy':True,'source_hashes_match':True,'peer_count':len(peers),'application_or_api_restarted':False,'secrets_returned':False}

def main():
 p=argparse.ArgumentParser();p.add_argument('--not-before',type=float,required=True);a=p.parse_args();print(json.dumps(verify(a.not_before)))
if __name__=='__main__':main()
