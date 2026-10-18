"""Read-only progress receipt; does not equate a running backup with verified recovery."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent;s=json.loads((root/'production-backup.json').read_text())
code='''import json,time
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 task=c.call('replication.query',[['id','=',TASK]])[0]
 jobs=c.call('core.get_jobs',[['id','=',JOB]])
 d=c.call('pool.dataset.query',[['id','=','caladan/enterprise/arrakis-recovery']])[0]
 pool=c.call('pool.query',[['name','=','caladan']])[0]
 ds=c.call('pool.dataset.query',[['id','^','caladan/enterprise/arrakis-recovery/production/']])
 print(json.dumps({'observed_at':time.time(),'task_id':TASK,'state':task['state'],'job':[{k:j.get(k) for k in ['id','state','progress','error']} for j in jobs],'destination_used_bytes':d['used']['parsed'],'destination_available_bytes':d['available']['parsed'],'pool_healthy':pool['healthy'],'pool_status':pool['status'],'datasets':[{'name':x['id'],'encrypted':x['encrypted'],'locked':x['locked'],'readonly':x['readonly']['value'],'used_bytes':x['used']['parsed']} for x in ds]},default=str))
'''.replace('TASK',str(s['task_id'])).replace('JOB',str(s['job_id']))
r=access.run(code);(root/'production-progress.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
