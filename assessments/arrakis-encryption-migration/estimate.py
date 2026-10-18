import sys,json,pathlib
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
code=r'''import subprocess,json,time,re
roots=['BACKUP','DATA','HOME','ISO','MEDIA','TIME_MACHINE_X','VM','daemon-logs']
rows=subprocess.check_output(['zfs','list','-H','-p','-t','snapshot','-o','name,creation','-s','creation','-d','1','Datastore00'],text=True).splitlines()
base=[x.split('\t') for x in rows if x.startswith('Datastore00@')];assert base,'No recursive source snapshots found'
snap=base[-1][0].split('@',1)[1];out={'observed_at':time.time(),'existing_snapshot':snap,'snapshot_created_at':int(base[-1][1]),'estimates':[],'data_sent':False,'new_snapshot_created':False}
for name in roots:
 ds='Datastore00/'+name;target=ds+'@'+snap
 p=subprocess.run(['zfs','send','-nP','-c','-R',target],capture_output=True,text=True,timeout=90)
 match=re.findall(r'^size\s+(\d+)\s*$',p.stdout+'\n'+p.stderr,re.M)
 out['estimates'].append({'dataset':ds,'exit':p.returncode,'estimated_stream_bytes':int(match[-1]) if match else None})
out['complete']=all(x['exit']==0 and x['estimated_stream_bytes'] is not None for x in out['estimates']);out['total_stream_bytes']=sum(x['estimated_stream_bytes'] or 0 for x in out['estimates']);print(json.dumps(out))
'''
try:
 r=t.host('arrakis',code,timeout=750);pathlib.Path(__file__).with_name('transfer-estimates.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
except Exception as e:print(json.dumps({'estimate_failed':type(e).__name__}));sys.exit(1)
