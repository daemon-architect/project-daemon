"""Read-only, secret-redacted network detection detail from existing evidence."""
from evidence_time import observation_stale
import json,re,sqlite3,time
from pathlib import Path
BASE=Path('/opt/daemon/state')
def read(path,default):
 try:return json.loads(path.read_text())
 except (OSError,ValueError):return default
def redact(value, _secret_values=None):
 if _secret_values is None:
  _secret_values=[]
  for p in Path('/opt/daemon/secrets/range').glob('*.json'):
   x=read(p,{})
   if isinstance(x,dict):
    _secret_values.extend(v for k,v in x.items() if isinstance(v,str) and len(v)>5 and re.search('password|secret|token',k,re.I))
 if isinstance(value,dict):return {k:redact(v,_secret_values) for k,v in value.items() if not re.search(r'password|passwd|secret|token|private.?key|authorization|cookie|api.?key|credential|access.?key',k,re.I)}
 if isinstance(value,list):return [redact(v,_secret_values) for v in value]
 if isinstance(value,str):
  if value.lstrip().startswith(('{','[')):
   try:return json.dumps(redact(json.loads(value),_secret_values))
   except (ValueError,TypeError):pass
  value=re.sub(r'(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]+',r'\1[REDACTED]',value)
  value=re.sub(r'-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----','[REDACTED PRIVATE KEY]',value,flags=re.S)
  value=re.sub(r'(https?://)[^/\s:@]+:[^/\s@]+@',r'\1[REDACTED]@',value)
  value=re.sub(r'(?i)((?:password|passwd|token|secret|authorization|api.?key)\s*[:=]\s*)([^\s,;]+)',r'\1[REDACTED]',value)
  for secret in _secret_values:value=value.replace(secret,'[REDACTED]')
  return value
 return value
def detail(pattern_id):
 if not isinstance(pattern_id,str) or not re.fullmatch(r'secpat-[a-f0-9]{16}',pattern_id):raise ValueError('Invalid pattern ID')
 source=read(BASE/'security-patterns.json',{});pattern=next((p for p in source.get('patterns',[]) if p.get('pattern_id')==pattern_id),None)
 if pattern is None:raise ValueError('Pattern no longer available')
 deep=read(BASE/'phoenix/argus-deep-current.json',{});enriched=deep.get('events',{})
 references={e.get('event_id') for e in pattern.get('evidence',[]) if e.get('event_id')};events=[]
 lookup=read(BASE/'phoenix/argus-event-index-current.json',{'available':False})
 lookup['stale'] = observation_stale(lookup,180,time.time())
 try:
  with sqlite3.connect('file:'+str(BASE/'phoenix/argus-event-index.sqlite')+'?mode=ro',uri=True,timeout=1) as db:
   selected=sorted(references)[:1000]
   for start in range(0,len(selected),250):
    batch=selected[start:start+250]
    if batch:
     for row in db.execute('SELECT body FROM events WHERE event_id IN ('+','.join('?' for _ in batch)+')',batch):events.append(json.loads(row[0]))
 except (OSError,sqlite3.Error,ValueError):lookup['available']=False
 lookup['references_beyond_request_cap']=max(0,len(references)-1000)
 normalized=[]
 for e in events:
  sec=e.get('security') or {};rule=sec.get('rule') or {};network=sec.get('network') or {};sensor=sec.get('sensor');action=rule.get('action')
  if isinstance(sensor,dict):sensor=sensor.get('name') or sensor.get('hostname') or sensor.get('id')
  if 'failure' in str(rule.get('name','')).lower():meaning='The detection rule reports unsuccessful authentication. The available record does not establish whether this was an expected mistake or malicious activity.'
  elif action=='allowed':meaning='The sensor observed matching traffic and reported it as allowed. This is a detection, not evidence of a blocking response or successful compromise.'
  else:meaning='The sensor reported traffic or an event matching this detection rule. Review the observed endpoints and rule context; this record alone does not establish compromise.'
  normalized.append({'event_id':e['event_id'],'timestamp':e.get('timestamp'),'severity':e.get('severity'),'reporting_sensor':sensor,'collector':e.get('source'),'rule':rule,'observed_network':network,'confirmed_impacted_assets':e.get('implicated_assets') or [],'asset_resolution':sec.get('asset_resolution') or [],'sensor_action':action,'response_action':None,'what_happened':e.get('reason') or rule.get('name'),'explanation':meaning,'module':sec.get('module'),'dataset':sec.get('dataset'),'source_record':e.get('evidence') or {},'original_log_available':False,'original_log_excerpt':None})
 for record in normalized:
  extra=enriched.get(record['event_id'],{});src=extra.get('original',{})
  log=src.get('message') or src.get('event',{}).get('original')
  record.update(original_log_available=bool(log),original_log_excerpt=str(log)[:16384] if log else None,deep_evidence_available=bool(extra),evidence_retrieved_at=extra.get('retrieved_at'),endpoint_context=src.get('host') or {},user_context=src.get('user') or {},event_context=src.get('event') or {},sensor_context=src.get('observer') or {},agent_context=src.get('agent') or {},protocol_context={k:src[k] for k in ('dns','http','url','tls','suricata') if k in src},process_context=src.get('process') or {},file_context=src.get('file') or {},network_context=src.get('network') or {},source_context=src.get('source') or {},destination_context=src.get('destination') or {},log_context=src.get('log') or {})
  record['response_action']=(src.get('response') or {}).get('action')
  record['sensor_action']=record['sensor_action'] or (src.get('suricata',{}).get('eve',{}).get('alert',{}).get('action'))
  record['reporting_sensor']=record['reporting_sensor'] or src.get('observer',{}).get('name') or src.get('observer',{}).get('hostname')
  if src.get('dns',{}).get('question',{}).get('name'):record['explanation']+=' DNS evidence identifies the queried domain '+str(src['dns']['question']['name'])+'.'
  if src.get('event',{}).get('outcome'):record['explanation']+=' The source recorded the event outcome as '+str(src['event']['outcome'])+'.'
 normalized.sort(key=lambda e:str(e.get('timestamp','')),reverse=True)
 return redact({'pattern':pattern,'source_generated_at':source.get('generated_at'),'events':normalized,'enrichment':{k:deep.get(k) for k in ('available','observed_at','references_requested','references_found','records_with_original_text','evidence_mode','error')},'matched_events':len(normalized),'referenced_events':len(references),'lookup':lookup,'unavailable_references':max(0,len(references)-len(normalized)),'limits':['Confirmed impacted hosts require explicit source attribution. Observed IPs are shown separately.','Sensor action and event outcome are distinct from remediation; response actions appear only when explicitly recorded.','Structured evidence is retrieved from existing ARGUS references with raw text and packet payloads excluded. Missing source fields are not inferred.','Historical event time is distinct from the current feed-generation time.']})
