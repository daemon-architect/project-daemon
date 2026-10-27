#!/usr/bin/python3
"""Bounded one-port management diagnostic with independent native rollback."""
import pathlib,sys,json,subprocess,datetime,time
B=pathlib.Path(__file__).parent
SWITCH=None
def api():
 global SWITCH
 if SWITCH is None:
  sys.path.insert(0,str(B.parent/'relayx-onion'));import switch
  SWITCH=switch
 return SWITCH
PORT='ether41';BOND='bond-forge02';BRIDGE='VLAN-BRIDGE'
TAG='DAEMON temporary Forge-02 recovery; automatic rollback'
TIMER='daemon-forge02-port-recovery-20261027.timer'
CP=B/'temporary-port-checkpoint.json';HOLD=B/'temporary-switch-recovery-active'
def record(name,value):
 p=B/name;q=p.with_suffix('.tmp');q.write_text(json.dumps(value,indent=2));q.chmod(0o600);q.replace(p)
def checkpoint():
 cp=json.loads(CP.read_text());assert set(cp.get('original_slaves',[]))=={'ether41','ether42'} and cp.get('port')==PORT and cp.get('bond')==BOND and cp.get('bridge')==BRIDGE and cp.get('temporary_management_vlan')==80,'Unexpected checkpoint scope'
 return cp

def current():
 bonds=api().rows('/interface bonding');bond=next(x for x in bonds if x.get('name')==BOND)
 ports=api().rows('/interface bridge port');native=[x for x in ports if x.get('interface')==PORT]
 return bond,native

def vlan_members(rowid):
 raw=api().call(':put [:serialize to=json {"tagged"=[/interface bridge vlan get '+rowid+' tagged];"untagged"=[/interface bridge vlan get '+rowid+' untagged]}]')
 v=json.loads(raw);assert isinstance(v.get('tagged'),list) and isinstance(v.get('untagged'),list);return v

def restore():
 prior=B/'temporary-port-rollback.json'
 if not HOLD.exists() and prior.exists() and json.loads(prior.read_text()).get('original_bond_restored'):
  print(json.dumps({'already_restored':True}));return
 cp=checkpoint();bond,ports=current();slaves=bond.get('slaves',[])
 if set(slaves) not in [set(cp['original_slaves']),{'ether42'}]:raise RuntimeError('Unexpected bond edit; hold retained for review')
 if any(x.get('comment')!=TAG or x.get('bridge')!=BRIDGE for x in ports):raise RuntimeError('Unexpected access port edit; hold retained for review')
 if 'original_ethernet_disabled' in cp:
  for name,disabled in cp['original_ethernet_disabled'].items():
   assert name in ['ether41','ether42'] and disabled is False
   row=next(x for x in api().rows('/interface ethernet') if x.get('name')==name)
   if row.get('disabled'):api().call('/interface ethernet enable [/interface ethernet find where name="'+name+'"]')
 for row in ports:
  api().call('/interface bridge port remove [/interface bridge port find where interface="'+PORT+'" and comment="'+TAG+'"]')
 if 'vlan_row_id' in cp:
  members=vlan_members(cp['vlan_row_id'])
  if PORT in members['tagged']:
   tagged=[x for x in members['tagged'] if x!=PORT];api().call('/interface bridge vlan set '+cp['vlan_row_id']+' tagged='+','.join(tagged))
 api().call('/interface bonding set [/interface bonding find where name="'+BOND+'"] slaves='+','.join(cp['original_slaves']))
 bond,ports=current();assert bond.get('slaves')==cp['original_slaves'] and not ports
 if 'vlan_row_id' in cp:
  members=vlan_members(cp['vlan_row_id']);assert PORT not in members['tagged']+members['untagged']
  assert all(set(cp['original_vlan_members'][k])<=set(members[k]) for k in ['tagged','untagged'])
 if 'original_ethernet_disabled' in cp:
  eth={x['name']:x.get('disabled') for x in api().rows('/interface ethernet') if x.get('name') in ['ether41','ether42']};assert eth==cp['original_ethernet_disabled'],'Administrative port state did not restore'
 HOLD.unlink(missing_ok=True)
 result={'observed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'original_bond_restored':True,'temporary_access_port_absent':True,'automatic_schedule_recovery_unheld':True}
 record('temporary-port-rollback.json',result)
 print(json.dumps(result))

def prepare():
 assert not HOLD.exists(),'Existing diagnostic hold must be resolved first'
 bond,ports=current();assert set(bond.get('slaves',[]))=={'ether41','ether42'} and bond.get('mode')=='802.3ad' and not ports
 rows=[x for x in api().rows('/interface bridge vlan') if not x.get('dynamic') and set(int(y) for y in x.get('vlan-ids',[]))=={80}];assert len(rows)==1;vlan_id=rows[0]['.id'];members=vlan_members(vlan_id);assert PORT not in members['tagged']+members['untagged']
 record('temporary-port-checkpoint.json',{'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'original_slaves':bond['slaves'],'port':PORT,'bond':BOND,'bridge':BRIDGE,'temporary_management_vlan':80,'vlan_row_id':vlan_id,'original_vlan_members':members,'scope':'One offline host port only; append/remove this one tagged management member while preserving all existing VLAN members. No firewall, VPN, DHCP, boot image or other port change.'})
 (B/'temporary-port-rollback.json').unlink(missing_ok=True)
 cp=json.loads(CP.read_text());eth=[x for x in api().rows('/interface ethernet') if x.get('name') in ['ether41','ether42']];assert len(eth)==2 and all(x.get('disabled') is False for x in eth);cp['original_ethernet_disabled']={x['name']:x['disabled'] for x in eth};record('temporary-port-checkpoint.json',cp)
 HOLD.touch(mode=0o600)
 for _ in range(35):
  p=subprocess.run(['systemctl','show','daemon-reboot-schedule-recovery-20261027.service','--property=ActiveState','--value'],capture_output=True,text=True,timeout=5)
  if p.returncode==0 and p.stdout.strip() not in ['active','activating','deactivating']:break
  time.sleep(1)
 else:raise RuntimeError('Existing recovery still running; do not change port')
 print(json.dumps({'checkpoint_saved':True,'schedule_release_held':True,'switch_changed':False}))

def apply():
 cp=checkpoint();assert HOLD.exists();bond,ports=current();assert bond.get('slaves')==cp['original_slaves'] and not ports
 p=subprocess.run(['systemctl','is-active','--quiet',TIMER],timeout=5);assert p.returncode==0,'Independent native rollback must be active first'
 members=vlan_members(cp['vlan_row_id']);assert members==cp['original_vlan_members'],'Concurrent VLAN edit; do not apply'
 due=datetime.datetime.fromisoformat(json.loads((B/'temporary-port-rollback-deadline.json').read_text())['restore_at_utc']);assert (due-datetime.datetime.now(datetime.timezone.utc)).total_seconds()>115,'Rollback deadline too close; do not start mutation'
 api().call('/interface bonding set [/interface bonding find where name="'+BOND+'"] slaves=ether42')
 api().call('/interface bridge port add bridge='+BRIDGE+' interface='+PORT+' pvid=1 ingress-filtering=yes frame-types=admit-only-vlan-tagged hw=yes comment="'+TAG+'"')
 api().call('/interface bridge vlan set '+cp['vlan_row_id']+' tagged='+','.join(members['tagged']+[PORT]))
 bond,ports=current();assert bond.get('slaves')==['ether42'] and len(ports)==1 and ports[0].get('pvid')==1 and ports[0].get('comment')==TAG
 for attempt in range(5):
  vlans=api().rows('/interface bridge vlan');admitted=[x for x in vlans if PORT in x.get('current-untagged',[]) or PORT in x.get('current-tagged',[])]
  if admitted and all(set(int(y) for y in x.get('vlan-ids',[]))=={80} and PORT in x.get('current-tagged',[]) for x in admitted):break
  time.sleep(1)
 else:raise RuntimeError('Temporary port did not become management-tagged-only; await rollback')
 result={'observed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'port':PORT,'temporary_tagged_management_access':True,'vlan':80,'other_host_port_retains_original_bond':True,'automatic_rollback_armed':True,'schedule_release_held':True}
 record('temporary-port-applied.json',result);print(json.dumps(result))

def bounce():
 cp=checkpoint();assert HOLD.exists();bond,ports=current();assert bond.get('slaves')==cp['original_slaves'] and not ports
 assert subprocess.run(['systemctl','is-active','--quiet',TIMER],timeout=5).returncode==0
 due=datetime.datetime.fromisoformat(json.loads((B/'temporary-port-rollback-deadline.json').read_text())['restore_at_utc']);assert (due-datetime.datetime.now(datetime.timezone.utc)).total_seconds()>50
 command=':local a [/interface ethernet find where name="ether42"]; :local b [/interface ethernet find where name="ether41"]; /interface ethernet disable $a; :delay 2s; /interface ethernet enable $a; :delay 1s; /interface ethernet disable $b; :delay 2s; /interface ethernet enable $b; :put "PORT_RECOVERY_DONE"'
 reply=api().call(command);assert 'PORT_RECOVERY_DONE' in reply
 eth=[x for x in api().rows('/interface ethernet') if x.get('name') in ['ether41','ether42']];assert len(eth)==2 and all(x.get('disabled') is False for x in eth)
 result={'observed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ports':['ether42','ether41'],'one_at_a_time_link_renegotiation_complete':True,'both_ports_enabled':True,'power_command_sent':False,'independent_rollback_armed':True};record('forge02-port-renegotiation.json',result);print(json.dumps(result))

if __name__=='__main__':
 try:
  action=sys.argv[1]
  {'prepare':prepare,'apply':apply,'rollback':restore,'bounce':bounce}[action]()
 except Exception as e:
  record('temporary-port-error.json',{'action':sys.argv[1] if len(sys.argv)>1 else 'missing','error_type':type(e).__name__,'scope':'Inspect checkpoint and rollback; no other port is authorized.'})
  print(json.dumps({'operation_failed':True,'error_type':type(e).__name__}));raise SystemExit(1)
