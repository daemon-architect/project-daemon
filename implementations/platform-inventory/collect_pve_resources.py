#!/usr/bin/python3
"""Run locally on Forge as root; read-only fixed Enterprise cohort."""
import subprocess,json,re,time
ids={100,501,521,522,523,525,529,531,532,540,541}
def get(path):return json.loads(subprocess.check_output(['pvesh','get',path,'--output-format','json'],text=True,timeout=15))
resources=get('/cluster/resources');rows=[]
for g in resources:
 if g.get('type')!='qemu' or g.get('vmid') not in ids:continue
 c=get('/nodes/forge-01/qemu/'+str(g['vmid'])+'/config');out={'vmid':g['vmid'],'name':g['name'],'observed_state':g.get('status'),'platform':{k:c[k] for k in ['cores','sockets','memory','balloon','cpu','machine','bios','scsihw','boot','onboot','startup','ostype'] if k in c},'disks':[],'external_dependencies':{'hardware_passthrough_present':any(k.startswith(('hostpci','usb')) for k in c),'custom_execution_present':any(k in c for k in ['args','hookscript']),'shared_folder_count':sum(bool(re.fullmatch(r'virtiofs\d+',k)) for k in c)}}
 for k,value in c.items():
  if not re.fullmatch(r'(?:scsi|virtio|sata|ide|efidisk|tpmstate)\d+',k):continue
  fields=dict(x.split('=',1) for x in str(value).split(',')[1:] if '=' in x)
  if fields.get('media')=='cdrom':continue
  provider=str(value).split(',',1)[0].split(':',1)[0]
  if provider not in {'local-lvm'}:provider='<UNREVIEWED_STORAGE_PROVIDER>'
  out['disks'].append({'bus':k,'storage':provider,'settings':{k:fields[k] for k in ['size','cache','discard','ssd','iothread','efitype','pre-enrolled-keys'] if k in fields}})
 rows.append(out)
s=get('/nodes/forge-01/status');print(json.dumps({'observed_at':time.time(),'hypervisor':{'cpuinfo':{k:v for k,v in s['cpuinfo'].items() if k in ['model','cores','cpus','sockets']},'reported_memory_bytes':s['memory']['total']},'guests':sorted(rows,key=lambda x:x['vmid']),'scope':'Read-only PVE configuration allowlist; no volume paths, credentials, notes, shared-folder names, MACs, UUIDs or addresses.'}))
