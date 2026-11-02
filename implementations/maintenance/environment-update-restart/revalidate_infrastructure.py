import sys,json,pathlib,time,concurrent.futures
D=pathlib.Path(__file__).parent;sys.path.insert(0,str(D));import environment_maintenance as m
base=json.loads((D/'infrastructure-baseline-local.json').read_text());out={}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
 fs={ex.submit(m.nas_health,n):n for n in ['arrakis','caladan']}
 fs[ex.submit(m.t.cerberus,m.CERB)]='cerberus'
 fs[ex.submit(m.switch.call,':put [/system resource get uptime]')]='relayx'
 for f in concurrent.futures.as_completed(fs):
  n=fs[f]
  try:out[n]=f.result()
  except Exception as e:out[n]={'error_type':type(e).__name__}
(D/'infrastructure-current-private.json').write_text(json.dumps(out,indent=2))
print(json.dumps({'current_keys':{n:list(v) if isinstance(v,dict) else 'uptime' for n,v in out.items()},'baseline_keys':list(base),'observed_at':time.time()}))
