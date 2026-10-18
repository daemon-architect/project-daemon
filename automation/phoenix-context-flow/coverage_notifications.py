#!/usr/bin/python3
"""Forward bounded coverage issues to the existing local Alertmanager receiver."""
import datetime,json,os,re,sys,time,urllib.request
from pathlib import Path
STATE=Path('/var/lib/daemon/coverage-alerts/state.json')
def iso(t):return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat()
def transition(health,old,now):
 previous=old.get('issues',{});current={};alerts=[]
 for issue in health.get('issues',[])[:100]:
  key=issue.get('id','');name=issue.get('system','');kind=issue.get('kind','')
  if not all(re.fullmatch(r'[A-Za-z0-9_.:-]{1,100}',x) for x in [key,name,kind]):continue
  first=previous.get(key,{}).get('first_seen',now);current[key]={'first_seen':first,'system':name,'kind':kind,'sent':previous.get(key,{}).get('sent',False)}
  if now-first<300:continue
  severity='critical' if issue.get('severity')=='critical' else 'warning'
  alerts.append({'labels':{'alertname':'EnterpriseTelemetryCoverage','environment':'Enterprise','system':name,'coverage_check':kind,'severity':severity},'annotations':{'summary':'Enterprise telemetry needs review: '+name,'description':'Open Phoenix > Security coverage for current evidence and collection gaps.'},'startsAt':iso(first),'endsAt':iso(now+600)})
  current[key].update(sent=True,severity=severity)
 for key,value in previous.items():
  if key not in current and value.get('sent'):
   alerts.append({'labels':{'alertname':'EnterpriseTelemetryCoverage','environment':'Enterprise','system':value['system'],'coverage_check':value['kind'],'severity':value.get('severity','warning')},'annotations':{'summary':'Enterprise telemetry coverage recovered'},'startsAt':iso(value['first_seen']),'endsAt':iso(now)})
 return alerts,{'observed_at':now,'issues':current}
def main():
 health=json.loads(sys.stdin.read(64001));assert len(json.dumps(health))<=64000
 now=time.time();assert abs(now-float(health['observed_at']))<180
 STATE.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 try:old=json.loads(STATE.read_text())
 except (OSError,ValueError):old={}
 alerts,new=transition(health,old,now)
 # An empty POST verifies API delivery without generating an alert.
 request=urllib.request.Request('http://127.0.0.1:9093/api/v2/alerts',data=json.dumps(alerts).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(request,timeout=3) as response:assert response.status in [200,202]
 tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(new));tmp.chmod(0o600);os.replace(tmp,STATE)
 print(json.dumps({'available':True,'observed_at':now,'submitted':len(alerts),'pending':sum(not x.get('sent') for x in new['issues'].values()),'receiver':'existing Alertmanager route','delay_seconds':300}))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'available':False,'error':'Coverage alert delivery unavailable'}));sys.exit(1)
