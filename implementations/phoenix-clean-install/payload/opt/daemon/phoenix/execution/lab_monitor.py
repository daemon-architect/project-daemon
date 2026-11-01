#!/usr/bin/env python3
"""Observe declared Forge guests; no switch/firewall access."""
import concurrent.futures,json,os,shlex,subprocess,time
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix')
SOURCE=r'''
import concurrent.futures,json,subprocess,time,base64
roles={610:'domain-controller',611:'domain-controller',620:'application-server',621:'database-server',622:'file-server',630:'dmz-web',640:'windows-workstation',641:'windows-workstation',642:'linux-endpoint',650:'adversary',660:'range-sensor'}
resources=json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--type','vm','--output-format','json']))
guests={g['vmid']:g for g in resources}
probe="""import json,subprocess
from pathlib import Path
p=Path('/opt/daemon/range/bootstrap-state.json')
r=json.loads(p.read_text()) if p.exists() else {'status':'not-configured'}
r['service_health']={s:subprocess.run(['systemctl','is-active','--quiet',s]).returncode==0 for s in r.get('services',[])}
print(json.dumps(r))
"""
windows_probe=r"""$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$c=Get-CimInstance Win32_ComputerSystem
$state=if(Test-Path 'C:\DAEMON\Build\state.json'){Get-Content 'C:\DAEMON\Build\state.json' -Raw|ConvertFrom-Json}else{$null}
$services=if($c.DomainRole -ge 4){@('NTDS','DNS','DFSR','Netlogon','Kdc','W32Time')}else{@('Netlogon','W32Time')}
$health=@{};foreach($s in $services){$health[$s]=((Get-Service $s -ErrorAction SilentlyContinue).Status -eq 'Running')}
$ready=($c.Domain -eq 'lab.daemon.home.arpa') -and -not ($health.Values -contains $false)
$shares=@();$replication=@();$dns=@()
if($c.DomainRole -ge 4){
 $shares=@(Get-SmbShare|Where-Object Name -in 'SYSVOL','NETLOGON'|ForEach-Object Name)
 $ready=$ready -and ($shares.Count -eq 2)
 $dns=@(Resolve-DnsName '_ldap._tcp.dc._msdcs.lab.daemon.home.arpa' -Type SRV -Server '127.0.0.1'|Where-Object Type -eq SRV|Select-Object NameTarget,Port)
 $ready=$ready -and ($dns.Count -gt 0)
 Import-Module ActiveDirectory
 $replication=@(Get-ADReplicationPartnerMetadata -Target $env:COMPUTERNAME -Scope Server|Select-Object LastReplicationResult,ConsecutiveReplicationFailures)
 if(@($replication|Where-Object LastReplicationResult -ne 0).Count -gt 0){$ready=$false}
}elseif($c.PartOfDomain){$ready=$ready -and (Test-ComputerSecureChannel)}else{$ready=$false}
$license=@();try{$license=@(Get-CimInstance SoftwareLicensingProduct -Filter "ApplicationID='55c92734-d682-4d71-983e-d6ec3f16059f'"|Where-Object {$_.Name -like 'Windows*' -and ($_.LicenseStatus -ne 0 -or $_.GracePeriodRemaining -gt 0)}|Select-Object Name,LicenseStatus,GracePeriodRemaining)}catch{}
$status=if($ready){'ready'}elseif($state){$state.status}else{'not-configured'}
if($c.DomainRole -ge 4 -and -not $ready){$status='degraded'}
[pscustomobject]@{status=$status;services=$services;service_health=$health;domain=$c.Domain;domain_role=$c.DomainRole;license=$license;timezone=(tzutil.exe /g);shares=$shares;replication=$replication;dns_records=$dns;phase=if($state){$state.phase}else{$null};error=if($state){$state.error}else{$null}}|ConvertTo-Json -Depth 4
"""
def inspect(vmid):
 g=guests.get(vmid,{})
 r={'vmid':vmid,'name':g.get('name'),'role':roles[vmid],'power':g.get('status','missing'),'status':'unavailable','addresses':[]}
 if r['power']!='running':return r
 try:
  command=['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(windows_probe.encode('utf-16le')).decode()] if vmid in {610,611,640,641} else ['python3','-c',probe]
  p=subprocess.run(['qm','guest','exec',str(vmid),'--timeout','20','--',*command],capture_output=True,text=True,timeout=24,check=True)
  data=json.loads(p.stdout)
  if data.get('exitcode') or not data.get('exited'):raise ValueError('Probe unavailable')
  state=json.loads(data['out-data'])
  allowed={'status','updated_at','services','service_health','endpoints','observation_scope','error','domain','domain_role','shares','replication','dns_records','phase','license','timezone'}
  r.update({k:v for k,v in state.items() if k in allowed})
  if r['status']=='ready' and not all(r.get('service_health',{}).values()):r['status']='degraded'
 except Exception:r['status']='agent-unavailable'
 try:
  data=json.loads(subprocess.check_output(['qm','guest','cmd',str(vmid),'network-get-interfaces'],timeout=6))
  r['addresses']=[a['ip-address'] for nic in data for a in nic.get('ip-addresses',[]) if a.get('ip-address-type')=='ipv4' and not a['ip-address'].startswith('127.')]
 except Exception:pass
 return r
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:labs=list(pool.map(inspect,roles))
print(json.dumps({'observed_at':time.time(),'guests':labs,'available':True,'source':'Forge-01 guest-agent role verification','blueprints':[{'id':'enterprise-01','network':'VLAN 60 lab / VLAN 70 DMZ; existing adversary guest VLAN 50','status':'partial','defined_guests':12,'debian_guests':7,'blockers':[*([] if all(g.get('status')=='ready' for g in labs if g['vmid'] in {610,611,640,641}) else ['Windows lab builds remain pending until guest evidence reports ready']),'Permanent Windows operation requires valid non-evaluation licenses; license material is unavailable','Adversary VLAN 50 conflicts with the user-defined SECURITY purpose; no attack execution is enabled']},{'id':'isolated-labs','network':'VLAN 60 LAB — user-confirmed segmentation','status':'design-reconciliation','defined_guests':7,'blockers':['Dedicated sandbox containment is not implemented or verified','Host isolation must be implemented within the approved VLAN/subnet design']}]}))
'''
def collect():
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.10','python3 -c '+shlex.quote(SOURCE)],capture_output=True,text=True,timeout=85,check=True)
 return json.loads(p.stdout)
def main():
 try:payload=collect()
 except Exception:payload={'available':False,'error':'Forge guest role verification unavailable','observed_at':time.time(),'guests':[]}
 path=ROOT/'labs-current.json';tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(payload));os.chmod(tmp,0o640);os.replace(tmp,path)
 print(json.dumps({'available':payload['available'],'guests':len(payload['guests'])}))
if __name__=='__main__':main()
