import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent
code=r'''import json,time,pathlib,re
from truenas_api_client import Client
def sample(c):
 tasks=c.call('replication.query',[['name','^','Arrakis encrypted recovery copy']]);t=next(x for x in tasks if x['id']==2)
 disks={}
 for line in pathlib.Path('/proc/diskstats').read_text().splitlines():
  f=line.split()
  if re.fullmatch(r'sd[a-z]+',f[2]):disks[f[2]]={'ops':int(f[3])+int(f[7]),'wait_ms':int(f[6])+int(f[10]),'busy_ms':int(f[12])}
 links={}
 for p in pathlib.Path('/sys/class/net').iterdir():
  if (p/'device').exists() and (p/'operstate').read_text().strip()=='up':links[p.name]={'rx':int((p/'statistics/rx_bytes').read_text()),'tx':int((p/'statistics/tx_bytes').read_text()),'speed_mbps':int((p/'speed').read_text())}
 cpu={}
 for line in pathlib.Path('/proc/stat').read_text().splitlines():
  f=line.split()
  if f[0].startswith('cpu'):v=list(map(int,f[1:9]));cpu[f[0]]={'total':sum(v),'idle':v[3]+v[4]}
 return {'tasks':[{'id':x['id'],'state':x['state'].get('state'),'progress':x['state'].get('progress',{})} for x in tasks],'at':time.time(),'state':t['state'].get('state'),'progress':t['state'].get('progress',{}),'links':links,'disks':disks,'cpu':cpu}
with Client(log_py_exceptions=False) as c:
 samples=[sample(c)]
 for _ in range(2):time.sleep(20);samples.append(sample(c))
 a,b=samples[0],samples[-1];dt=b['at']-a['at'];pa=a['progress'];pb=b['progress'];rate=None
 if pa.get('dataset')==pb.get('dataset') and pa.get('snapshot')==pb.get('snapshot') and pb.get('bytes_sent',0)>=pa.get('bytes_sent',0):rate=(pb['bytes_sent']-pa['bytes_sent'])/dt
 links={n:{'rx_mbps':round((v['rx']-a['links'][n]['rx'])*8/dt/1e6,1),'tx_mbps':round((v['tx']-a['links'][n]['tx'])*8/dt/1e6,1),'capacity_mbps':v['speed_mbps']} for n,v in b['links'].items() if n in a['links']}
 disks={n:{'busy_percent':round((v['busy_ms']-a['disks'][n]['busy_ms'])/dt/10,1),'average_wait_ms':round((v['wait_ms']-a['disks'][n]['wait_ms'])/max(1,v['ops']-a['disks'][n]['ops']),1)} for n,v in b['disks'].items() if n in a['disks']}
 cpus={n:round(100*(1-(v['idle']-a['cpu'][n]['idle'])/max(1,v['total']-a['cpu'][n]['total'])),1) for n,v in b['cpu'].items()}
 print(json.dumps({'tasks':b['tasks'],'aggregate_link_rx_mbps':round(sum(v['rx_mbps'] for v in links.values()),1),'observed_at':b['at'],'sample_seconds':round(dt,1),'state':b['state'],'stream_bytes_per_second':rate,'stream_mib_per_second':round(rate/1024**2,1) if rate else None,'progress':pb,'links':links,'disk_activity':disks,'aggregate_cpu_busy_percent':cpus['cpu'],'busiest_cpu_percent':max(v for n,v in cpus.items() if n!='cpu')}))
'''
r=access.run(code,timeout=100);(root/'parallel-speed.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
