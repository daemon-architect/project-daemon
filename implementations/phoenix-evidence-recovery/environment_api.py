"""Serve the precomputed model; never collect remotely in a web request."""
import json,pathlib,time
PATH=pathlib.Path('/var/lib/phoenix-model/current.json')
def payload():
 now=time.time()
 try:
  if PATH.stat().st_size>500000:raise ValueError('oversized')
  d=json.loads(PATH.read_text())
 except (OSError,ValueError):return {'available':False,'observed_at':None,'stale':True,'nodes':[],'edges':[],'sources':[],'checks':[],'incidents':[],'paths':[],'changes':[]}
 d['stale']=not -5<=now-d.get('observed_at',0)<=180
 valid={s['id']:not d['stale'] and s.get('status')=='current' and -5<=now-s.get('observed_at',0)<=s['max_age_seconds'] for s in d['sources']}
 for s in d['sources']:
  if not valid[s['id']]:s['status']='unknown'
 for n in d['nodes']:
  if not valid.get(n['source']):n['status']='unknown';n['detail']='Current evidence unavailable. Last observation retained for context.'
 for c in d['checks']:
  if d['stale'] or not -5<=now-c.get('observed_at',0)<=c.get('max_age_seconds',180) or c.get('firewall') and not valid.get('firewall'):c['status']='unknown'
  if c.get('policy') and (d['stale'] or not valid.get('policy')):c['policy']['status']='unknown'
 for p in d['paths']:
  if d['stale'] or p['id']=='media' and not valid.get('proton') or p['id'].startswith('boundary-') and (not valid.get('media') or p['status']=='verified' and not valid.get('firewall')):p['status']='unknown'
 audit=d.get('audit_delivery',{})
 if d['stale'] or not -5<=now-audit.get('observed_at',0)<=300:
  audit['current']=False
  for row in audit.get('rows',[]):row['status']='unknown';row['completion_status']='unknown'
 for row in d.get('defense',[]):
  if d['stale'] or not -5<=now-row.get('observed_at',0)<=720:row['status']='unknown';row['detail']='Current evidence unavailable; old results are not proof of health.'
 for i in d['incidents']:i['stale']=d['stale'] or not -5<=now-i.get('observed_at',0)<=i.get('max_age_seconds',300)
 return d

CASE_PATH=pathlib.Path('/var/lib/phoenix-model/cases.json')
def cases(case_id=None):
 import re
 if case_id is not None and not re.fullmatch(r'[0-9a-f]{24}',case_id):raise ValueError('Invalid investigation identifier')
 try:
  if CASE_PATH.stat().st_size>4*1024**2:raise ValueError('oversized')
  d=json.loads(CASE_PATH.read_text())
 except (OSError,ValueError):return {'available':False,'cases':[],'sources':[]}
 d['stale']=not -5<=time.time()-d.get('observed_at',0)<=300
 for source in d['sources']:source['current']=bool(source.get('current') and -5<=time.time()-source.get('observed_at',0)<=600)
 if case_id:
  case=next((c for c in d['cases'] if c['id']==case_id),None)
  return {'available':case is not None,'case':case,'stale':d['stale'],'observed_at':d['observed_at'],'limits':d.get('limits','Evidence limits unavailable'),'sources':d['sources']}
 d['cases']=[{k:v for k,v in c.items() if k not in ['alerts','context','next_steps','interpretation']} for c in d['cases']]
 return d
