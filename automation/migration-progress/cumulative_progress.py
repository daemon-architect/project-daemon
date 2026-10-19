"""Read-only stream accounting: do not treat a per-snapshot counter as chain progress."""
import json,pathlib,re,subprocess,time

def sender_sample(target):
 rows=[]
 for p in pathlib.Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:
   title=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace').strip()
   if not title.startswith('zfs: sending '+target.split('@',1)[0]+'@'):continue
   io={k:int(v) for k,v in (line.split(':') for line in (p/'io').read_text().splitlines())}
   start=(p/'stat').read_text().rsplit(')',1)[1].split()[19]
   boot=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()
   rows.append({'identity':boot+':'+p.name+':'+start,'written_bytes':io['wchar'],'observed_at':time.time()})
  except (OSError,ValueError):continue
 if len(rows)!=1:return {'available':False,'reason':'Expected exactly one matching sender'}
 return {'available':True,**rows[0]}

def reconcile(sample,previous,config,now):
 out={'available':False,'basis':'Sender process cumulative write accounting; approximate stream progress, not verified storage content','observed_at':now}
 if not sample.get('available'):return dict(out,reason='Sender observation unavailable')
 if sample.get('identity')!=config['identity']:return dict(out,reason='Sender identity changed; require a new stream baseline')
 if now-sample['observed_at']>180:return dict(out,reason='Sender observation stale')
 sent=sample['written_bytes'];total=config['estimated_stream_bytes']
 if sent<0 or total<=0 or sent>total*1.1:return dict(out,reason='Stream counters outside expected bounds')
 out.update(available=True,identity=sample['identity'],written_bytes=sent,estimated_stream_bytes=total,percent=round(min(99.9,100*sent/total),1),remaining_estimated_bytes=max(0,total-sent),rate_bytes_per_second=None,eta_seconds=None)
 samples=list(previous.get('samples',[])) if previous.get('identity')==sample['identity'] else []
 if samples and (sent<samples[-1]['bytes'] or now<=samples[-1]['at']):return dict(out,available=False,reason='Counter reset or non-increasing observation time',samples=[])
 samples=[x for x in samples if now-x['at']<=600];samples.append({'at':now,'bytes':sent});out['samples']=samples[-15:]
 if len(samples)>1 and now-samples[0]['at']>=10:
  rate=(sent-samples[0]['bytes'])/(now-samples[0]['at']);out['rate_bytes_per_second']=round(rate)
  if rate>0:out['eta_seconds']=round(out['remaining_estimated_bytes']/rate)
 return out

def enrich(migration,previous,config,source):
 if migration.get('task_state')!='RUNNING':return
 result=reconcile(source,previous.get('cumulative_progress',{}),config,time.time());migration['cumulative_progress']=result
 migration['native_snapshot_progress']=migration.get('progress',{})
 if result['available']:
  p=dict(migration.get('progress',{}));p.update(bytes_sent=result['written_bytes'],bytes_total=result['estimated_stream_bytes'],counter_scope='whole current intermediate-snapshot chain',estimated=True);migration['progress']=p
  for task in migration.get('tasks',[]):
   if task.get('id')==config['task_id']:task['native_snapshot_progress']=task.get('progress',{});task['progress']=p
 else:
  # Do not keep presenting a known misleading native counter as overall progress.
  migration['progress']={k:v for k,v in migration.get('progress',{}).items() if k not in ['bytes_sent','bytes_total']}
  for task in migration.get('tasks',[]):
   if task.get('id')==config['task_id']:task['progress']={k:v for k,v in task.get('progress',{}).items() if k not in ['bytes_sent','bytes_total']}
