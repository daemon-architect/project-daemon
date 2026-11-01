"""Interpret bounded source records without inventing missing network evidence."""
import csv, ipaddress, json, re
from datetime import datetime, timezone
STATES={'S0':'Originator traffic observed; no responder traffic recorded','S1':'Connection established; termination not observed','SF':'Connection established and closed normally','REJ':'Connection attempt rejected','S2':'Originator close observed; responder close not observed','S3':'Responder close observed; originator close not observed','RSTO':'Originator reset the connection','RSTR':'Responder reset the connection','RSTOS0':'Originator reset; responder SYN reply not observed','RSTRH':'Responder reset; originator SYN not observed','SH':'Originator SYN and close observed; responder SYN reply not observed','SHR':'Responder reply and close observed; originator opening not observed','OTH':'Midstream traffic observed; opening not recorded'}
def get(d,path,default=None):
 for key in path.split('.'):
  if not isinstance(d,dict):return default
  d=d.get(key)
  if d is None:return default
 return d

def first(*values):return next((v for v in values if v is not None and v!='' and v!=[]),None)
def array(v):return v if isinstance(v,list) else [] if v is None else [v]
def number(v):
 try:return float(v) if v is not None and v!='' else None
 except (ValueError,TypeError):return None

def network(ip):
 try:
  a=ipaddress.ip_address(ip)
  for cidr,name in [('192.168.80.0/24','Infrastructure'),('192.168.60.0/24','Lab'),('192.168.160.0/24','Sandbox'),('192.168.70.0/24','DMZ'),('192.168.2.0/24','Wi-Fi'),('192.168.1.0/24','Core')]:
   if a in ipaddress.ip_network(cidr):return name
  if a.is_multicast:return 'Multicast'
  if a.is_link_local:return 'Link-local'
  if a.is_private:return 'Other private network'
  return 'Public network'
 except (ValueError,TypeError):return 'Unattributed'

def parse_firewall(message):
 m=re.search(r'(?<![\w])\d+,\d*,[^,]*,[^,]*,[^,]+,[^,]+,(?:pass|block|reject|nat|rdr|scrub),',str(message))
 if not m:return {}
 try:
  p=next(csv.reader([str(message)[m.start():].strip()]));v=p[8]
  if v=='4':offset=20;proto=p[16];length=p[17];src=p[18];dst=p[19];ttl=p[11]
  elif v=='6':offset=17;proto=p[12];length=p[14];src=p[15];dst=p[16];ttl=p[11]
  else:return {}
  ipaddress.ip_address(src);ipaddress.ip_address(dst)
  out={'rule_number':p[0],'rule_id':p[3],'interface':p[4],'reason':p[5],'action':p[6],'direction':p[7],'ip_version':v,'transport':proto,'packet_bytes':number(length),'source_ip':src,'destination_ip':dst,'ttl':ttl}
  if proto.lower() in ['tcp','udp'] and len(p)>=offset+3:
   out.update(source_port=number(p[offset]),destination_port=number(p[offset+1]),payload_bytes=number(p[offset+2]))
   if proto.lower()=='tcp' and len(p)>offset+3:out['tcp_flags']=p[offset+3]
  elif len(p)>offset:out['protocol_detail']=', '.join(p[offset:])[:500]
  return out
 except (IndexError,ValueError,csv.Error):return {}

def interpret(x,kind,labels=None):
 labels=labels or {};raw={}
 try:
  candidate=json.loads(first(x.get('message'),get(x,'event.original')) or '{}')
  if isinstance(candidate,dict):raw=candidate
 except (ValueError,TypeError):pass
 fw=parse_firewall(first(x.get('message'),get(x,'event.original')) or '') if kind=='firewall' else {}
 src=first(fw.get('source_ip'),get(x,'source.ip'),raw.get('id.orig_h'));dst=first(fw.get('destination_ip'),get(x,'destination.ip'),raw.get('id.resp_h'))
 sp=first(fw.get('source_port'),get(x,'source.port'),raw.get('id.orig_p'));dp=first(fw.get('destination_port'),get(x,'destination.port'),raw.get('id.resp_p'))
 t={'kind':kind,'event_time':first(x.get('@timestamp'),raw.get('ts')),'ingested_at':get(x,'event.ingested'),'source_ip':src,'source_port':sp,'destination_ip':dst,'destination_port':dp,'source_network':network(src),'destination_network':network(dst),'transport':first(fw.get('transport'),get(x,'network.transport'),raw.get('proto')),'protocol':first(get(x,'network.protocol'),raw.get('service')),'sensor':first(get(x,'observer.name'),get(x,'observer.hostname')),'reporting_host':first(get(x,'log.syslog.hostname'),get(x,'host.name')),'dataset':get(x,'event.dataset'),'connection_id':first(raw.get('uid'),get(x,'zeek.session_id')),'community_id':first(get(x,'network.community_id'),raw.get('community_id')),'vlan':first(get(x,'network.vlan.id'),raw.get('vlan'))}
 if isinstance(t['event_time'],(int,float)):t['event_time']=datetime.fromtimestamp(t['event_time'],timezone.utc).isoformat()
 if kind=='dns':
  name=first(get(x,'dns.question.name'),get(x,'dns.query.name'),raw.get('query'));qt=first(get(x,'dns.question.type'),get(x,'dns.query.type_name'),raw.get('qtype_name'))
  answers=first(raw.get('answers'),get(x,'dns.answers'),get(x,'dns.response.answers'))
  rows=[];ttls=array(first(get(x,'dns.ttl'),raw.get('TTLs')))
  for i,a in enumerate(array(answers)):
   if isinstance(a,dict):
    values=array(first(a.get('data'),a.get('answer'),a.get('name')));types=array(a.get('type'));times=array(a.get('ttl'))
    for j,value in enumerate(values):
     if isinstance(value,(str,int,float)):rows.append({'answer':str(value),'type':types[j] if j<len(types) else types[0] if len(types)==1 else None,'ttl':times[j] if j<len(times) else times[0] if len(times)==1 else None})
   else:
    try:typ='AAAA' if ipaddress.ip_address(str(a)).version==6 else 'A'
    except ValueError:typ=qt if qt not in ['A','AAAA'] else 'Alias / name'
    rows.append({'answer':str(a),'type':typ,'ttl':ttls[i] if i<len(ttls) else None})
  rows=[r for r in rows if r['answer'] is not None]
  code=first(get(x,'dns.response_code'),get(x,'dns.response.code_name'),get(x,'dns.response.code'),raw.get('rcode_name'),raw.get('rcode'))
  codes={'0':'NOERROR','1':'FORMERR','2':'SERVFAIL','3':'NXDOMAIN','4':'NOTIMP','5':'REFUSED'};code=codes.get(str(code),code)
  addresses=[]
  for a in rows:
   try:addresses.append(str(ipaddress.ip_address(a['answer'])))
   except ValueError:pass
  rejected=first(get(x,'dns.query.rejected'),raw.get('rejected'))
  result='Answers observed' if rows else 'Response error' if code not in [None,'NOERROR'] else 'Response without answers' if code is not None else 'Query only / response not observed'
  suffix=' returned '+', '.join(a['answer'] for a in rows) if rows else ' returned '+str(code)+' without answer records' if code is not None else '; no answer was recorded by this sensor'
  summary=(str(src or 'Unknown client')+' asked '+str(dst or 'Unknown resolver')+' for '+str(qt or 'an unspecified type')+' '+str(name or 'an unrecorded name')+suffix+'.')
  t.update(summary=summary,dns_name=name,dns_type=qt,dns_response=code,dns_result=result,dns_answers=rows,resolved_addresses=addresses,dns_rejected=rejected,dns_transaction_id=first(get(x,'dns.id'),raw.get('trans_id')),authoritative=first(get(x,'dns.authoritative'),raw.get('AA')),truncated=first(get(x,'dns.truncated'),raw.get('TC')),recursion_desired=first(get(x,'dns.recursion.desired'),raw.get('RD')),recursion_available=first(get(x,'dns.recursion.available'),raw.get('RA')),outcome=result)
 elif kind=='connections':
  state=first(get(x,'zeek.connection.state'),raw.get('conn_state'));duration=number(raw.get('duration'));ns=number(get(x,'event.duration'))
  if duration is None and ns is not None:duration=ns/1e9
  t.update(connection_state=state,state_meaning=STATES.get(state,'Connection state not recorded' if state is None else 'Unrecognized recorded state'),duration_seconds=duration,source_bytes=first(get(x,'source.bytes'),raw.get('orig_bytes')),destination_bytes=first(get(x,'destination.bytes'),raw.get('resp_bytes')),source_packets=first(get(x,'source.packets'),raw.get('orig_pkts')),destination_packets=first(get(x,'destination.packets'),raw.get('resp_pkts')),source_ip_bytes=raw.get('orig_ip_bytes'),destination_ip_bytes=raw.get('resp_ip_bytes'),missed_bytes=raw.get('missed_bytes'),history=raw.get('history'),outcome=state or 'Not recorded')
  t['summary']=str(src or 'Unknown originator')+' → '+str(dst or 'Unknown responder')+' using '+str(t['protocol'] or t['transport'] or 'an unrecorded protocol')+'. '+t['state_meaning']+'.'
 elif kind=='firewall':
  rule=labels.get('rules',{}).get(fw.get('rule_id'),{});interfaces=labels.get('interfaces',{});interface=fw.get('interface')
  t.update(fw);t.update(rule_name=first(get(x,'rule.name'),rule.get('description')),rule_label_observed_at=labels.get('observed_at'),interface_name=interfaces.get(interface),outcome=fw.get('action') or get(x,'event.action') or 'System event')
  action={'pass':'Allowed','block':'Blocked','reject':'Rejected','nat':'Recorded address translation for','rdr':'Recorded destination redirection for','scrub':'Normalized'}.get(fw.get('action'),str(fw.get('action') or 'Recorded'))
  if fw:t['summary']=action+' '+str(t['transport'] or '')+' traffic '+str(src)+(':'+str(int(sp)) if sp is not None else '')+' → '+str(dst)+(':'+str(int(dp)) if dp is not None else '')+' on '+str(t.get('interface_name') or interface or 'an unrecorded interface')+' ('+str(fw.get('direction'))+').'
  else:
   msg=str(first(x.get('message'),get(x,'event.original')) or 'No event message supplied');m=re.match(r'^<\d+>1\s+\S+\s+\S+\s+(\S+)\s+\S+\s+\S+\s+(?:-|\[[^\]]*\])\s+(.*)',msg,re.S)
   t['application']=first(get(x,'log.syslog.appname'),m.group(1) if m else None);t['summary']=m.group(2).strip() if m else msg;t['parser_status']='System message / unsupported packet format'
 else:
  t['summary']=first(get(x,'rule.name'),get(x,'suricata.eve.alert.signature'),x.get('message'),'Sensor event without a description');t['outcome']=first(get(x,'event.action'),get(x,'suricata.eve.alert.action'),'Not recorded')
 return t

def enrich(data,labels=None):
 aggs=data.get('aggregations',{});groups=[('firewall',aggs.get('cerberus',{})),('firewall',aggs.get('isolation_probes',{}))]
 groups += [(('dns' if k=='dns_responses' else k),g) for k,g in aggs.get('telemetry_samples',{}).get('buckets',{}).items()]
 for kind,g in groups:
  for h in g.get('recent',{}).get('hits',{}).get('hits',[]):
   x=h.get('_source',{})
   try:x['phoenix_telemetry']=interpret(x,kind,labels)
   except (ValueError,TypeError,IndexError,KeyError,OverflowError):
    x['phoenix_telemetry']={'kind':kind,'event_time':x.get('@timestamp'),'summary':'This source record uses an unsupported field shape. Read its original evidence for analysis.','parser_status':'Partial interpretation; original evidence retained'}
    data['interpretation_errors']=data.get('interpretation_errors',0)+1
 return data
