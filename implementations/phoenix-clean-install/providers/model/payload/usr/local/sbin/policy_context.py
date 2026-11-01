"""Allowlisted current policy context, distinct from historical packet attribution."""
def context(check,observation,now):
 p=observation.get('policy_evidence',{});at=p.get('observed_at',0)
 if observation.get('available') is not True or observation.get('error') or p.get('available') is not True or not isinstance(at,(int,float)) or not -5<=now-at<=180:return None
 rid=(check.get('firewall') or {}).get('rule_id');r=p.get('rules',{}).get(rid)
 if not isinstance(r,dict):return {'status':'unknown','observed_at':at,'description':'Matched rule absent from the bounded current configuration sample','routes':[]}
 runtime=[{k:x.get(k) for k in ['number','action','direction','interface','quick','logged']} for x in r.get('runtime',[])[:8] if isinstance(x,dict)]
 matches=bool(runtime) and all(x.get('action')=='block' and x.get('direction')=='in' and x.get('interface')==r.get('device') and x.get('quick') is True and x.get('logged') is True for x in runtime)
 routes=[]
 for side in ['source','destination']:
  target=check.get(side);route=p.get('routes',{}).get(target,{})
  routes.append({'side':side,'target':target,'available':route.get('available') is True,**{k:str(route.get(k,''))[:100] for k in ['destination','mask','gateway','interface','flags','fib']}})
 return {'status':'consistent' if r.get('enabled') is True and r.get('action')=='block' and matches else 'changed','observed_at':at,'description':str(r.get('description',''))[:240],'enabled':r.get('enabled') is True,'action':str(r.get('action',''))[:30],'device':str(r.get('device',''))[:80],'runtime':runtime,'routes':routes}
