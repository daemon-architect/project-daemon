"""Bounded evidence interpretation. No network calls, remediation or causal guesses."""
import math, statistics
GOOD={'passed','verified','available','running','reachable','current'}
BAD={'failed','degraded','offline'}
def fresh(at,now,ttl=180):
 try:return -5<=now-float(at)<=ttl
 except (ValueError,TypeError):return False
def numeric(v):
 try:
  n=float(str(v).split()[0]);return n if math.isfinite(n) else None
 except (ValueError,TypeError,IndexError):return None
def summarize(model,data,history,now):
 sources={s['id']:s for s in model['sources']};nodes={n['id']:n for n in model['nodes']};edges=model['edges']
 def current(s):
  x=sources.get(s,{})
  return x.get('status')=='current' and fresh(x.get('observed_at'),now,x.get('max_age_seconds',180))
 def upstream(ident):
  seen=set();todo=[ident]
  while todo and len(seen)<100:
   dst=todo.pop()
   for e in edges:
    if e['to']==dst and e['from'] not in seen and e['from']!=ident:seen.add(e['from']);todo.append(e['from'])
  return [nodes[x] for x in sorted(seen) if x in nodes]
 diagnoses=[]
 for i in model['incidents'][:30]:
  live=fresh(i.get('observed_at'),now,i.get('max_age_seconds',300))
  related=upstream(i.get('node'));failed=[n for n in related if current(n.get('source')) and n.get('status') in BAD]
  unknown=[n for n in related if not current(n.get('source')) or n.get('status')=='unknown']
  direct=nodes.get(i.get('node'),{});title=i.get('title','Observed issue');text=(title+' '+i.get('detail','')).lower()
  kind='availability';next_steps=['Review the direct check and its time before acting.','Inspect the earliest failed dependency; retest the affected service after any correction.'];page='operate'
  if 'capture' in text or 'drop' in text:
   kind='detection visibility';page='investigations';next_steps=['Compare Argus capture loss with interface and sensor CPU/memory trends over the same interval.','Check mirror/TAP direction, duplicate delivery and sensor queue saturation before changing detection rules.','Retain the degraded status until a fresh capture window confirms recovery.']
  elif any(t in text for t in ['sonarr','radarr','import','plex','download']):
   kind='media delivery';page='plex';next_steps=['Open the matching queue or delivery record and read the block reason.','Check staging capacity, destination mount and media verification before retrying.','Use existing guarded controls; do not override privacy or scanning holds.']
  elif any(t in text for t in ['log','canary','telemetry']):
   kind='logging coverage';page='investigations';next_steps=['Compare last received event with the collector freshness limit.','Check producer, delivery transport and indexed receipt separately.','Retest the existing harmless canary after correcting the failed stage.']
  elif any(t in text for t in ['proton','gateway','egress']):
   kind='traffic path';next_steps=['Compare measured tunnel reachability, loss and the media acquisition gate.','Check application-originated public IP before claiming an egress path.','Preserve WG1 management and the downloader fail-closed policy.']
  vmid=direct.get('vmid')
  if vmid is None:
   vmid=next((n.get('vmid') for n in related if n.get('kind')=='machine' and n.get('vmid')),None)
  hypotheses=[{'name':n['name'],'status':n['status'],'evidence':n.get('detail',''),'observed_at':n.get('observed_at'),'classification':'Correlated failed dependency; causal relationship not established'} for n in failed[:6]]
  diagnoses.append({'id':i['id'],'title':title,'status':i.get('status') if live else 'unknown','observed_at':i.get('observed_at'), 'max_age_seconds':i.get('max_age_seconds',300),'category':kind,'observation':i.get('detail','') if live else 'Observation expired; refresh the evidence before acting.', 'conclusion':'Failed upstream dependencies warrant checking first.' if live and failed else 'Direct symptom observed; the root cause is not established.' if live else 'Current condition is unknown.', 'hypotheses':hypotheses if live else [],'unknown_dependencies':[n['name'] for n in unknown[:10]],'potential_impact':[nodes[x]['name'] for x in i.get('impact',[])[:15] if x in nodes], 'next_steps':next_steps,'page':page,'vmid':vmid,'priority':(3 if not live else 0 if kind=='detection visibility' else 1 if failed else 2)})
 diagnoses.sort(key=lambda x:(x['priority'],x['title']))
 metrics=[]
 for c in model['checks']:
  if c['id'] in ['forge','cerberus','phoenix','sab']:
   metrics.append((c['id']+'-latency',c['name']+' TCP response','ms',numeric(c.get('latency_ms')),c.get('observed_at'),c.get('status')=='passed' and fresh(c.get('observed_at'),now)))
 p=data.get('proton',{})
 for key,name,unit in [('gateway_delay','Proton gateway latency','ms'),('gateway_loss','Proton gateway loss','%')]:
  metrics.append((key,name,unit,numeric(p.get(key)),p.get('observed_at'),current('proton')))
 out_history={};trends=[]
 for ident,name,unit,value,at,valid in metrics:
  series=[x for x in history.get(ident,[]) if isinstance(x,list) and len(x)==2 and numeric(x[1]) is not None and fresh(x[0],now,86400)]
  if valid and value is not None and value>=0 and at and (not series or at>series[-1][0]):
   if not series or at-series[-1][0]>=120:series.append([at,value])
  valid=valid and value is not None
  series=series[-720:];out_history[ident]=series
  baseline=[x[1] for x in series[:-1]] if series and series[-1][0]==at else [x[1] for x in series]
  median=statistics.median(baseline) if baseline else None
  deviation=valid and value is not None and len(baseline)>=10 and value>max((median or 0)*2,(median or 0)+(2 if unit=='%' else 10))
  trends.append({'id':ident,'name':name,'unit':unit,'value':value if valid else None,'observed_at':at,'status':'unknown' if not valid else 'elevated' if deviation else 'learning' if len(baseline)<10 else 'within baseline','median':round(median,2) if median is not None else None,'samples':len(series),'span_seconds':round(series[-1][0]-series[0][0]) if len(series)>1 else 0,'history':series[-60:],'interpretation':'Observer-to-listener connection latency, not application throughput.' if ident.endswith('-latency') else 'Gateway monitor measurement, not an application speed test.'})
 paths=[]
 for path in model['paths']:
  row=dict(path);row['evidence_type']='Source checks with firewall correlation' if path['id'].startswith('boundary-') else 'Listener checks only' if path['id']=='operator' else 'No active source-side proof' if path['id']=='isolation' else 'Tunnel verifier and acquisition policy gate'
  if path['id']=='media':
   live=current('proton');row['status']=path['status'] if live else 'unknown'
   row['observed_at']=p.get('observed_at');row['facts']=[{'label':k,'value':str(v) if live else 'Unknown'} for k,v in [('Tunnel probe',p.get('tunnel_probe_passed')),('Gateway status',p.get('gateway_status')),('Gateway loss',p.get('gateway_loss')),('Media acquisition',p.get('media_acquisition')),('WAN fallback available',p.get('wan_fallback_available'))]]
   row['limit']='No per-client public-IP measurement or deliberate provider-outage test is present in this source. A healthy gateway alone does not prove application egress or fail-closed behavior.'
  else:row['facts']=[];row['limit']=path['detail']
  paths.append(row)
 coverage=[{'name':s.get('name',s['id']),'status':'current' if current(s['id']) else 'unknown','observed_at':s.get('observed_at'),'limit':s.get('max_age_seconds')} for s in model['sources']]
 events=[]
 for c in model.get('changes',[])[:20]:
  events.append({'name':c['name'],'event':c['event'],'observed_at':c['at'],'fields':c.get('fields',[]),'actor':'Not established by inventory comparison','security_relevance':'Review service reachability; a changed URL does not prove public exposure.' if 'url' in c.get('fields',[]) else 'Review network classification and dependencies.' if any(x in c.get('fields',[]) for x in ['zone','environment','relationships']) else 'Inventory change; impact requires verification.'})
 return {'version':1,'observed_at':now,'diagnoses':diagnoses,'trends':trends,'paths':paths,'coverage':coverage,'changes':events,'recovery_policy':{'execution':'Existing authenticated, guarded Phoenix operations only','prechecks':'Current target identity, required storage and existing action-specific guards','verification':'Read the completion record and independently retest the affected service','rollback':'Use a recorded backup or checkpoint only after checking its scope and current validity','automatic_remediation':False}},out_history
