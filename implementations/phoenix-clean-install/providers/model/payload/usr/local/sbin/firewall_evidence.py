"""Exact, time-bounded attribution of scheduled probes to collected firewall records."""
import datetime

def stamp(x):
 try:return float(x) if isinstance(x,(int,float)) else datetime.datetime.fromisoformat(str(x).replace('Z','+00:00')).timestamp()
 except (ValueError,TypeError):return 0

def number(x):
 try:
  n=int(x);return n if not isinstance(x,bool) and float(x)==n and 1<=n<=65535 else None
 except (ValueError,TypeError,OverflowError):return None

def correlate(check,coverage,now):
 if coverage.get('available') is not True or coverage.get('error') or not 0<=now-stamp(coverage.get('observed_at'))<=300:return None
 if not number(check.get('source_port')) or not number(check.get('port')):return None
 groups=coverage.get('aggregations',{});hits=groups.get('isolation_probes',{}).get('recent',{}).get('hits',{}).get('hits',[])+groups.get('cerberus',{}).get('recent',{}).get('hits',{}).get('hits',[])
 for hit in hits[:300]:
  p=hit.get('_source',{}).get('phoenix_telemetry',{});at=stamp(p.get('event_time'))
  if p.get('kind')!='firewall' or str(p.get('reporting_host','')).lower() not in ['cerberus','cerberus.daemon.home.arpa']:continue
  if p.get('transport')!='tcp' or p.get('direction')!='in' or p.get('action')!='block':continue
  if (p.get('source_ip'),p.get('destination_ip'),number(p.get('source_port')),number(p.get('destination_port')))!=(check.get('source'),check.get('destination'),number(check.get('source_port')),number(check.get('port'))):continue
  if not at or not 0<=now-at<=1100 or abs(at-stamp(check.get('observed_at')))>10:continue
  return {'action':'block','event_time':at,'interface':str(p.get('interface') or '')[:80],'interface_name':str(p.get('interface_name') or '')[:120],'rule_id':str(p.get('rule_id') or '')[:100],'rule_number':str(p.get('rule_number') or '')[:30],'rule_name':str(p.get('rule_name') or '')[:240],'rule_label_observed_at':stamp(p.get('rule_label_observed_at')),'collected_at':stamp(coverage.get('observed_at')),'match':'Exact IPv4 TCP addresses and ports within 10 seconds; Cerberus inbound block','record_id':str(hit.get('_id') or '')[:150]}
 return None
