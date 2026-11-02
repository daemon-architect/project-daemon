#!/usr/bin/python3
"""Guarded migration of the current existing receipt producer; no source-agent action."""
import argparse,fcntl,grp,hashlib,json,os,pathlib,shutil,stat,time
import install as kit
import delivery_assurance as d
import switch_functional_input as functional
OLD_PATHS=frozenset(['/usr/local/sbin/daemon-coverage-receipts',str(kit.UNIT),str(kit.TIMER),str(d.QUERY)])
def digest(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def baseline(value):
 if not isinstance(value,dict) or set(value)!=OLD_PATHS or any(not isinstance(x,str) or len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in value.values()):raise ValueError('Exact four-file baseline required')
 for name,wanted in value.items():
  if digest(d.protected(name,1048576))!=wanted:raise ValueError('Existing source changed; no write')
 return value

def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',type=pathlib.Path,required=True);p.add_argument('--site',type=pathlib.Path,required=True);a=p.parse_args()
 if os.geteuid()!=0:raise PermissionError('Root required')
 expected=baseline(json.loads(d.protected(a.baseline,32768,True).read_text()));cfg=d.load_config(a.site);rows=kit.payload();new_module=pathlib.Path('/usr/local/lib/daemon/delivery_assurance.py')
 if new_module.exists() or kit.CONFIG.parent.exists() or kit.STATE.exists() or kit.POLICY.exists() or kit.LEGACY.is_symlink():raise ValueError('Existing new-provider namespace requires review')
 old_data=d.protected(kit.LEGACY,1048576).read_bytes();prior=json.loads(old_data)
 if prior.get('available') is not True or {x['name'] for x in prior.get('hosts',[])}!={x['name'] for x in cfg['targets']}:raise ValueError('Native source cohort differs')
 if (kit.B/kit.TIMER.name).read_bytes()!=kit.TIMER.read_bytes():raise ValueError('Native timer changed; no migration')
 if kit.run('systemctl','is-enabled',kit.TIMER.name).stdout.strip()!='enabled' or kit.run('systemctl','is-active',kit.TIMER.name).stdout.strip()!='active':raise ValueError('Expected enabled timer')
 functional_config=functional.CONFIG if functional.CONFIG.exists() else None
 if functional_config:
  data=d.strict_loads(d.protected(functional_config,65536,True).read_text())
  if data.get('receipts',{}).get('delivery')!=functional.OLD:raise ValueError('Unexpected existing functional consumer')
 lock=pathlib.Path('/var/lib/daemon/coverage-freshness/lock').open('a');deadline=time.monotonic()+45
 while True:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
  except BlockingIOError:
   if time.monotonic()>=deadline:raise ValueError('Guardian did not finish naturally')
   time.sleep(1)
 cp=pathlib.Path('/var/backups/daemon')/('delivery-provider-'+str(time.time_ns()));cp.mkdir(mode=0o700);saved={};written={};linked=False;created=False;stopped=False;functional_stopped=False
 try:
  for name in [*sorted(OLD_PATHS),str(kit.LEGACY),*([str(functional_config)] if functional_config else [])]:
   path=pathlib.Path(name);st=path.stat();target=cp/(str(len(saved))+'.original');shutil.copy2(path,target);target.chmod(0o600);saved[name]={'backup':target,'mode':st.st_mode&0o777,'uid':st.st_uid,'gid':st.st_gid,'sha256':digest(path)}
  props=dict(x.split('=',1) for x in kit.run('systemctl','show',kit.UNIT.name,'-p','ActiveState','-p','Result').stdout.splitlines())
  if props.get('ActiveState') not in ['inactive','failed'] or props.get('Result')!='success':raise ValueError('Collector must finish normally before migration')
  kit.run('systemctl','stop',kit.TIMER.name);stopped=True;baseline(expected)
  if functional_config:
   kit.run('systemctl','stop','daemon-functional-assurance.timer');functional_stopped=True
   if kit.run('systemctl','show','daemon-functional-assurance.service','-p','ActiveState','--value').stdout.strip() not in ['inactive','failed']:raise ValueError('Functional collector is still running; retry after completion')
  if kit.run('systemctl','show',kit.UNIT.name,'-p','ActiveState','--value').stdout.strip() not in ['inactive','failed']:raise ValueError('Collector started concurrently; retry after it finishes')
  if kit.LEGACY.read_bytes()!=old_data:raise ValueError('Concurrent observation; retry after review')
  gid=grp.getgrnam('phoenix-web').gr_gid;kit.CONFIG.parent.mkdir(mode=0o700,parents=True);created=True;kit.STATE.mkdir(mode=0o750);os.chown(kit.STATE,0,gid)
  kit.put(kit.CONFIG,(json.dumps(cfg,indent=2)+'\n').encode(),0o600);written[str(kit.CONFIG)]=digest(kit.CONFIG)
  for row in rows:
   if row['destination']==str(kit.TIMER):continue
   kit.put(row['destination'],(kit.B/row['source']).read_bytes(),row['mode']);written[row['destination']]=row['sha256']
  kit.put(kit.POLICY,d.policy(cfg).encode(),0o644);written[str(kit.POLICY)]=digest(kit.POLICY);kit.put(kit.STATE/'current.json',old_data,0o640,0,gid)
  if functional_config:
   functional.apply(saved[str(functional_config)]['sha256']);written[str(functional_config)]=digest(functional_config)
  link=kit.LEGACY.with_suffix('.delivery-link');assert not link.exists() and not link.is_symlink();link.symlink_to(kit.STATE/'current.json');os.replace(link,kit.LEGACY);linked=True
  kit.run('systemd-analyze','verify',str(kit.UNIT),str(kit.TIMER));kit.run('systemctl','daemon-reload');started=time.time();kit.run('systemctl','start',kit.UNIT.name);current=json.loads((kit.STATE/'current.json').read_text())
  if current.get('available') is not True or current.get('transport')!='explicit_pinned_ssh' or current.get('observed_at',0)<=started or {x['name'] for x in current.get('hosts',[])}!={x['name'] for x in cfg['targets']} or any(x.get('collection_state')!='healthy' or x.get('delivery',{}).get('state') not in ['verified','pending'] for x in current['hosts']):raise ValueError('Native source/query contract failed; rollback required')
  if digest(kit.TIMER)!=expected[str(kit.TIMER)]:raise ValueError('Timer changed during migration')
  kit.run('systemctl','enable','--now',kit.TIMER.name);stopped=False
  if functional_stopped:kit.run('systemctl','start','daemon-functional-assurance.timer');functional_stopped=False
  print(json.dumps({'observed_at':time.time(),'deployed':True,'cutover_started_at':started,'checkpoint':cp.name,'source_hashes':written,'target_count':len(cfg['targets']),'peer_count':len(d.peers(cfg)),'delivery_summary':current['delivery_summary'],'identity_and_host_pins_preserved':True,'server_key_authority_unchanged':True,'timer_bytes_preserved':True,'agent_or_application_action':False,'new_probe_submitted':False,'later_natural_acceptance_pending':True}))
 except Exception:
  if created:
   # Never restore over another writer or while a collector may still be running.
   props=dict(x.split('=',1) for x in kit.run('systemctl','show',kit.UNIT.name,'-p','ActiveState').stdout.splitlines())
   if props.get('ActiveState') in ['active','activating','deactivating']:raise RuntimeError('Collector still active; protected checkpoint retained for review') from None
   for name,wanted in written.items():
    if not pathlib.Path(name).is_file() or digest(name)!=wanted:raise RuntimeError('Concurrent source change; protected checkpoint retained') from None
   for name,meta in saved.items():
    if name in written:continue
    path=pathlib.Path(name)
    if name==str(kit.LEGACY) and linked:
     if not path.is_symlink() or path.resolve()!=kit.STATE/'current.json':raise RuntimeError('Concurrent consumer change; checkpoint retained')
    elif digest(path)!=meta['sha256']:raise RuntimeError('Concurrent original-file change; checkpoint retained')
   for name,meta in saved.items():
    path=pathlib.Path(name);temp=path.with_suffix('.delivery-rollback');assert not temp.exists() and not temp.is_symlink();shutil.copy2(meta['backup'],temp);os.chmod(temp,meta['mode']);os.chown(temp,meta['uid'],meta['gid']);os.replace(temp,path)
   for name in written:
    if name not in saved:pathlib.Path(name).unlink()
   failed=kit.STATE/'current.json'
   if failed.is_file():shutil.copy2(failed,cp/'failed-derived.json');os.chmod(cp/'failed-derived.json',0o600);failed.unlink()
   for pth in [kit.STATE/'lock']:
    if pth.exists():pth.unlink()
   if kit.STATE.exists() and not any(kit.STATE.iterdir()):kit.STATE.rmdir()
   if kit.CONFIG.parent.exists() and not any(kit.CONFIG.parent.iterdir()):kit.CONFIG.parent.rmdir()
   kit.run('systemctl','daemon-reload')
  if stopped:kit.run('systemctl','start',kit.TIMER.name)
  if functional_stopped:kit.run('systemctl','start','daemon-functional-assurance.timer')
  raise
 finally:lock.close()
if __name__=='__main__':main()
