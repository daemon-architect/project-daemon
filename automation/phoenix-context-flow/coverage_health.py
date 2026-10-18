"""Deterministic telemetry checks; no network calls, secrets or raw events."""
import datetime,re,time

def stamp(value):
 if isinstance(value,(float,int)): return value
 try:
  d=datetime.datetime.fromisoformat(str(value).replace('/', '-').replace('Z','+00:00'));return (d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)).timestamp()
 except (ValueError,TypeError):return None

def canonical(value):
 return re.sub('[^a-z0-9]','',str(value).lower().split('.')[0].removeprefix('daemon-'))

def evaluate(data,inventory=None,now=None):
 now=time.time() if now is None else now;inventory=inventory or {};issues=[]
 def add(system,kind,message,severity='warning'):
  issues.append({'id':canonical(system)+':'+kind,'system':system,'kind':kind,'severity':severity,'message':message})
 def stale(value,seconds):
  t=stamp(value);return t is None or now-t>seconds or t>now+300
 c=data.get('endpoint_coverage',{});n=data.get('network_coverage',{})
 if not data.get('available') or not c.get('available') or stale(c.get('observed_at'),180):
  add('Wazuh','observer','Current agent evidence is unavailable or older than three minutes.','critical')
  return {'observed_at':now,'status':'unavailable','issues':issues,'checked_agents':0}
 index=data.get('index_coverage',{})
 if not index.get('available') or stale(index.get('observed_at'),600):add('WAZUH-INDEXER','index-evidence','Indexed-alert evidence is unavailable or older than ten minutes.','critical')
 inventory_fresh=inventory.get('available') and not stale(inventory.get('observed_at'),300)
 offline={canonical(g.get('name')) for g in inventory.get('guests',[]) if g.get('status')=='stopped'} if inventory_fresh else set()
 checked=0
 for a in c.get('agents',[]):
  name=a.get('name','Unknown agent')
  if canonical(name) in offline:continue
  checked+=1
  if not a.get('status','').startswith('Active'):
   add(name,'connection','Agent is disconnected; no current powered-off inventory exemption.','critical');continue
  l=a.get('log_collection',{});iv=a.get('inventory',{})
  if not l.get('available'):add(name,'collector','Log collection statistics are unavailable.')
  elif stale(l.get('observed_at'),180):add(name,'collector-stale','Log collection statistics are stale.')
  elif l.get('interval_drops',0)>0:add(name,'drops',str(l['interval_drops'])+' events dropped in the latest interval.','critical')
  if not iv.get('available'):add(name,'inventory','Package inventory is unavailable.')
 if not n.get('available') or stale(n.get('observed_at'),180):add('LOG','forwarding-observer','Forwarded-source collection evidence is unavailable or stale.','critical')
 else:
  native={canonical(a.get('name')) for a in c.get('agents',[])}
  for s in n.get('sources',[]):
   name=s.get('name','Unknown source')
   if canonical(name) in native or canonical(name) in offline:continue
   if not s.get('watched_files'):add(name,'forwarding','No source files are watched by the LOG agent.','critical')
   if s.get('interval_drops',0)>0:add(name,'forwarded-drops',str(s['interval_drops'])+' forwarded events dropped in the latest interval.','critical')
   if stale(s.get('last_log_at'),24*3600):add(name,'source-silence','No source log arrival recorded within 24 hours; verify source and forwarding. This does not establish an outage.')
 return {'observed_at':now,'status':'critical' if any(i['severity']=='critical' for i in issues) else 'review' if issues else 'healthy','issues':issues,'checked_agents':checked,'intentionally_offline':len(offline),'inventory_freshness':'Package-row timestamps are not scan completion times; freshness requires a separate completion receipt.','scope':'Collection health only; does not establish complete indexing, compliance, or absence of threats.'}
