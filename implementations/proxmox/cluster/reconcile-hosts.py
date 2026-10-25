import sys,json,pathlib
sys.path.insert(0,'r430-proxmox');from integrate import host,node
entries={'forge-01':('192.168.80.10','forge-01.daemon.home.arpa'),'forge-02':('192.168.80.14','forge-02.daemon.home.arpa'),'quorum-01':('192.168.80.15','quorum-01.daemon.home.arpa')}
code=r'''import pathlib,json,sys,subprocess,time,shutil,socket
v=json.load(sys.stdin);p=pathlib.Path('/etc/hosts');old=p.read_text();stamp=str(time.time_ns());backup=pathlib.Path('/root/daemon-integration-checkpoints')/stamp;backup.mkdir(parents=True,mode=0o700)
shutil.copy2(p,backup/'hosts');lines=old.splitlines();added=[]
for short,(address,fqdn) in v.items():
 matching=[l for l in lines if short in l.split('#',1)[0].split()[1:] or fqdn in l.split('#',1)[0].split()[1:]]
 assert all(l.split()[0]==address for l in matching),'Conflicting existing host mapping'
 if not matching:lines.append(address+'\t'+fqdn+' '+short);added.append(short)
p.write_text('\n'.join(lines)+'\n')
try:
 for short,(address,fqdn) in v.items():assert socket.gethostbyname(fqdn)==address and socket.gethostbyname(short)==address
except Exception:
 p.write_text(old);raise
print(json.dumps({'added':added,'resolution_verified':True,'checkpoint':str(backup)}))'''
results={}
for label,fn in [('forge01',lambda c,d:host('forge',c,d)),('forge02',node)]:results[label]=fn(code,entries)
results['historical_cleanup']=host('forge',r'''import pathlib,json,subprocess,time
p=pathlib.Path('/var/lib/daemon/controller-replacement');current=json.loads((p/'current.json').read_text());retired=json.loads((p/'candidate-retirement.json').read_text());recovery=json.loads((p/'post-cutover-recovery.json').read_text())
assert current['state']=='promoted_to_production' and retired['temporary_build_vm_removed'] and recovery['native_vma_verified']
assert 'running' in subprocess.check_output(['qm','status','523'],text=True)
assert subprocess.run(['qm','status','543'],capture_output=True).returncode!=0
assert not subprocess.run(['grep','-rl','controller-replacement-sync','/etc/systemd/system','/usr/local/sbin'],capture_output=True,text=True).stdout.strip()
receipt={'observed_at':time.time(),'historical_failure_superseded':True,'accepted_production_vmid':523,'retired_candidate_vmid':543,'evidence_preserved':True,'rerun_performed':False}
(p/'historical-failure-resolution.json').write_text(json.dumps(receipt,indent=2));subprocess.run(['systemctl','reset-failed','daemon-controller-replacement-sync.service'],check=True,capture_output=True)
receipt['remaining_failed_units']=subprocess.check_output(['systemctl','--failed','--no-legend','--no-pager'],text=True).strip();print(json.dumps(receipt))''')
pathlib.Path('r430-proxmox/host-reconciliation.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
