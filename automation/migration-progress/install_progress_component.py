"""Install the progress integration into the existing Phoenix Caladan collector."""
import argparse,json,os,pathlib,re,time

def install(config_path,collector):
 if os.geteuid()!=0:raise SystemExit('Run on the controller as root')
 cfg=json.loads(pathlib.Path(config_path).read_text())
 required={'identity','target','estimated_stream_bytes','task_id','source_host'}
 if set(cfg)!=required or not all(isinstance(cfg[k],str) for k in ['identity','target','source_host']):raise ValueError('Invalid configuration schema')
 if not re.fullmatch(r'[A-Za-z0-9.-]+',cfg['source_host']):raise ValueError('Use a hostname or IPv4 address, not SSH options')
 if '<' in ''.join(cfg[k] for k in ['identity','target','source_host']):raise ValueError('Replace placeholders with privately verified values')
 if not isinstance(cfg['estimated_stream_bytes'],int) or cfg['estimated_stream_bytes']<=0:raise ValueError('Invalid stream estimate')
 p=pathlib.Path(collector);old=p.read_text();needle=" m=d.get('migration',{})"
 if old.count(needle)!=1 or 'cumulative_progress' in old:raise ValueError('Unsupported or already modified collector; inspect before applying')
 module=pathlib.Path(__file__).with_name('cumulative_progress.py').read_text();compile(module,'cumulative_progress.py','exec')
 extra='''
 if m.get('available') and m.get('task_state')=='RUNNING':
  import cumulative_progress
  try:
   cfg=json.loads(pathlib.Path('/opt/daemon/state/phoenix/migration-progress-config.json').read_text())
   source_code=pathlib.Path('/usr/local/sbin/cumulative_progress.py').read_text()+"\\nprint(json.dumps(sender_sample("+repr(cfg['target'])+")))"
   result=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@'+cfg['source_host'],'python3 -'],input=source_code,capture_output=True,text=True,timeout=10)
   sample=json.loads(result.stdout) if result.returncode==0 else {'available':False}
   cumulative_progress.enrich(m,previous,cfg,sample)
  except Exception:
   m['cumulative_progress']={'available':False,'reason':'Cumulative stream observation unavailable'}
   m['progress']={k:v for k,v in m.get('progress',{}).items() if k not in ['bytes_sent','bytes_total']}
'''
 candidate=old.replace(needle,needle+extra,1);compile(candidate,str(p),'exec')
 checkpoint=pathlib.Path('/var/backups/daemon')/('migration-progress-'+str(time.time_ns()));checkpoint.mkdir(parents=True);(checkpoint/p.name).write_text(old)
 dest=pathlib.Path('/usr/local/sbin/cumulative_progress.py');dest.write_text(module);dest.chmod(0o644)
 c=pathlib.Path('/opt/daemon/state/phoenix/migration-progress-config.json');c.write_text(json.dumps(cfg));c.chmod(0o600)
 temp=p.with_name(p.name+'.progress-next');temp.write_text(candidate);temp.chmod(p.stat().st_mode&0o777);os.replace(temp,p)
 print(json.dumps({'installed':True,'rollback_collector':str(checkpoint/p.name),'replication_changed':False}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--collector',default='/usr/local/sbin/daemon-caladan-network');a=p.parse_args();install(a.config,a.collector)
