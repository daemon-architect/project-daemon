import json,subprocess,time
vms=json.loads(subprocess.check_output(['pvesh','get','/nodes/forge-01/qemu','--output-format','json'],text=True));out={'observed_at':time.time(),'guests':[]}
for x in vms:
 name=x.get('name','');n=name.lower()
 if n.startswith(('range-','sandbox-')):continue
 if not any(k in n for k in ['ctrl','phoenix','mon-','log-','issuing','ca-','argus','wazuh','git','ops','plex','media-download','media-ops']):continue
 cfg=json.loads(subprocess.check_output(['pvesh','get','/nodes/forge-01/qemu/'+str(x['vmid'])+'/config','--output-format','json'],text=True));r={k:x.get(k) for k in ['vmid','name','status','cpus','maxmem','maxdisk']};r['configuration']={k:cfg.get(k) for k in ['cores','sockets','memory','balloon','cpu','bios','machine','ostype','scsihw','boot','onboot','startup','agent','protection','vmgenid'] if k in cfg and k!='vmgenid'};r['storage']=[];r['network']=[];r['virtiofs']=[]
 for k,value in cfg.items():
  if k.startswith(('scsi','sata','virtio','ide','efidisk','tpmstate')) and k not in ['scsihw'] and not k.startswith('virtiofs') and isinstance(value,str) and ':' in value.split(',')[0]:
   a=value.split(',');o=dict(y.split('=',1) for y in a[1:] if '=' in y);r['storage'].append({'slot':k,'storage_id':a[0].split(':')[0],**{k:o[k] for k in ['size','discard','iothread','ssd','cache','media','backup','ro'] if k in o}})
  if k.startswith('net') and isinstance(value,str):
   a=value.split(',');o=dict(y.split('=',1) for y in a if '=' in y);r['network'].append({'slot':k,'model':a[0].split('=')[0],**{k:o[k] for k in ['bridge','tag','firewall','link_down','queues','mtu'] if k in o}})
  if k.startswith('virtiofs') and isinstance(value,str):
   a=value.split(',');o=dict(y.split('=',1) for y in a if '=' in y);tag=o.get('dirid',a[0]);
   if tag in ['plex-media','media-downloads','media-inbox']:r['virtiofs'].append({'slot':k,'mapping':tag})
 out['guests'].append(r)
print(json.dumps(out))
