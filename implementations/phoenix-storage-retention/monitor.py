"""Observe the known Arrakis storage host without changing its configuration."""
import json,subprocess,time,os
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix')
def main():
 data={'available':False,'address':'NAS_MANAGEMENT_ADDRESS','name':'ARRAKIS','role':'Forge shared storage','observed_at':time.time()}
 command="hostname; uname -s; zpool list -Hp -o name,size,alloc,free,health; zpool status; zfs list -Hp -o name,used,avail,mountpoint -t filesystem; python3 /var/lib/daemon/storage-retention/probe.py"
 try:
  p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@NAS_MANAGEMENT_ADDRESS',command],capture_output=True,text=True,timeout=20)
  if p.returncode:raise RuntimeError('Storage read-only probe unavailable')
  lines=p.stdout.splitlines();data.update(available=True,hostname=lines[0],os=lines[1],pools=[],datasets=[],scrub=[],errors=[])
  for line in lines[2:]:
   if line.startswith('RETENTION_JSON='):
    data['retention']=json.loads(line.split('=',1)[1]);continue
   fields=line.split('\t')
   if len(fields)==5 and all(v.isdigit() for v in fields[1:4]):data['pools'].append(dict(zip(['name','size_bytes','used_bytes','free_bytes','health'],[fields[0],int(fields[1]),int(fields[2]),int(fields[3]),fields[4]])))
   if len(fields)==4 and fields[1].isdigit() and fields[2].isdigit() and ('Datastore00' in fields[0]):data['datasets'].append({'name':fields[0],'used_bytes':int(fields[1]),'available_bytes':int(fields[2]),'mountpoint':fields[3]})
   if line.strip().startswith('scan:'):data['scrub'].append(line.strip()[5:].strip())
   if line.strip().startswith('errors:'):data['errors'].append(line.strip()[7:].strip())
 except Exception:data['error']='Arrakis storage telemetry unavailable'
 tmp=ROOT/'arrakis-current.tmp';tmp.write_text(json.dumps(data));tmp.chmod(0o640);os.replace(tmp,ROOT/'arrakis-current.json')
if __name__=='__main__':main()
