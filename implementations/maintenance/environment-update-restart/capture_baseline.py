"""Capture original boot observations before an authorized maintenance attempt."""
import concurrent.futures,json,os,pathlib,time
import environment_maintenance as m
D=pathlib.Path(__file__).parent;target=D/'infrastructure-baseline-local.json'
if target.exists() or target.is_symlink() or (D/'started').exists() or (D/'current.json').exists():raise SystemExit('Existing operation evidence: refusing a retroactive baseline')
os.umask(0o077);cfg=json.loads((D/'plan.json').read_text());m.preflight(cfg);out={}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
 fs={ex.submit(m.nas_health,n):n for n in ['arrakis','caladan']};fs[ex.submit(m.t.cerberus,m.CERB)]='cerberus';fs[ex.submit(m.switch.call,':put [/system resource get uptime]')]='relayx'
 for f in concurrent.futures.as_completed(fs):out[fs[f]]=f.result()
for name in ['arrakis','caladan']:
 if not m.healthy_nas(out[name]):raise RuntimeError('Storage changed during baseline collection')
c=out['cerberus']
if not (c['dns_running'] and c['filter_enabled'] and c['wireguard_available'] and not c['update_running'] and not c['firmware_worker_active']):raise RuntimeError('Firewall changed during baseline collection')
out['relayx']={'uptime':out['relayx']};out['observed_at']=time.time()
with target.open('x') as stream:json.dump(out,stream,indent=2)
target.chmod(0o600);print(json.dumps({'captured':True,'scope':'Four original infrastructure boot observations; values retained locally'}))
