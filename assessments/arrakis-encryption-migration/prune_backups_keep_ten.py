"""One-shot native backup pruning; retain ten logged-success archives, preserve migration snapshots."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops')
import tls_logging as t
ROOT=Path(__file__).parent
CHECK=r'''import subprocess,json
snap='Datastore00/BACKUP@migration-encryption-20261018T135052Z'
def run(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=45).strip()
assert 'daemon-encryption-migration' in run('zfs','holds','-H',snap)
assert run('zpool','list','-H','-o','health','Datastore00')=='ONLINE'
print(json.dumps({'held_snapshot_guid':run('zfs','get','-H','-o','value','guid',snap),'hold_present':True,'source_pool_healthy':True}))
'''
WORKER=r'''import json,subprocess,os,re,collections,time,sys
apply=json.load(sys.stdin)['apply'];base='/nodes/forge-01/storage/BACKUP'
def get(path,*args):return json.loads(subprocess.check_output(['pvesh','get',path,*args,'--output-format','json'],text=True,stderr=subprocess.PIPE,timeout=120))
def idle():
 tasks=get('/nodes/forge-01/tasks','--source','active')
 assert not any(x.get('type') in ['vzdump','qmrestore','vzrestore','imgcopy','vzdump-prune'] for x in tasks),'Concurrent storage operation'
def inventory():
 return {x['volid']:x for x in get(base+'/content','--content','backup')}
def good(v):
 name=v['volid'].split('/',1)[1]
 if not re.fullmatch(r'vzdump-(qemu|lxc)-\d+-[0-9_:-]+\.(vma|tar)\.(zst|gz|lzo)',name):return False
 p='/mnt/pve/BACKUP/dump/'+name
 if os.path.islink(p) or not os.path.isfile(p) or v['size']<=1048576:return False
 log=re.sub(r'\.(vma|tar)\.(zst|gz|lzo)$','',p)+'.log'
 if not os.path.isfile(log):return False
 with open(log,errors='replace') as f:txt=f.read()[-65536:]
 return bool(re.search(r'Finished Backup of VM|TASK OK',txt)) and not bool(re.search(r'TASK ERROR|Backup failed',txt))
def protected(v):
 # Inspect notes locally only; never export note text.
 return bool(re.search(r'baseline|sealed|recovery|restore|migration|protect',v.get('notes',''),re.I)) or os.path.exists('/mnt/pve/BACKUP/dump/'+v['volid'].split('/',1)[1]+'.protected')
idle();before=inventory();rows=get(base+'/prunebackups','--prune-backups','keep-last=10');groups=collections.defaultdict(list)
for r in rows:groups[r['vmid']].append(r)
result={'observed_at':time.time(),'apply':apply,'policy':'ten newest successful backups per VM; preserve protected/baseline groups and unindexed archives','groups':[],'deleted':0,'removed_logical_bytes':0,'snapshots_modified':False}
for vm,rs in sorted(groups.items()):
 remove=[r for r in rs if r['mark']=='remove'];keep=[r for r in rs if r['mark']!='remove']
 if not remove:continue
 entry={'vmid':vm,'candidate_count':len(remove)}
 if sum(good(before[r['volid']]) for r in keep)<10:
  entry['state']='SKIPPED_INSUFFICIENT_SUCCESS_EVIDENCE';result['groups'].append(entry);continue
 if any(protected(before[r['volid']]) for r in remove):
  entry['state']='SKIPPED_PROTECTED_RECOVERY_REFERENCE';result['groups'].append(entry);continue
 if not all(good(before[r['volid']]) for r in remove):
  entry['state']='SKIPPED_UNCERTAIN_ARCHIVES';result['groups'].append(entry);continue
 entry['candidate_bytes']=sum(before[r['volid']]['size'] for r in remove)
 if not apply:entry['state']='ELIGIBLE';result['groups'].append(entry);continue
 idle()
 current=get(base+'/prunebackups','--prune-backups','keep-last=10','--vmid',str(vm))
 assert {(x['volid'],x['mark']) for x in current}=={(x['volid'],x['mark']) for x in rs},'Inventory changed'
 # Native API respects archive protection and maintains sidecar metadata.
 subprocess.run(['pvesh','delete',base+'/prunebackups','--prune-backups','keep-last=10','--vmid',str(vm)],capture_output=True,check=True,timeout=120)
 after=inventory();retained=[v for v in after.values() if v.get('vmid')==vm]
 assert all(r['volid'] in after for r in keep),'Retained backup missing'
 assert sum(good(v) for v in retained)>=10,'Retained successful count below ten'
 gone=[r for r in remove if r['volid'] not in after]
 assert len(gone)==len(remove),'Incomplete native prune'
 entry.update(state='PRUNED',remaining=len(retained),retained_success_evidence=sum(good(v) for v in retained))
 result['deleted']+=len(gone);result['removed_logical_bytes']+=entry['candidate_bytes'];result['groups'].append(entry)
 checkpoint='/root/daemon-backup-retention-receipt.json'
 fd=os.open(checkpoint,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2)
final=inventory()
assert all(v in final for v in before if not any(g['vmid']==before[v].get('vmid') and g['state']=='PRUNED' for g in result['groups']))
result['remaining_archives']=len(final);result['limits']='Success log and size checks are not full restore tests. Held migration snapshot retains removed live-file blocks; no immediate physical-space reclaim claimed.'
print(json.dumps(result))
'''
apply='--apply' in sys.argv
pre=t.host('arrakis',CHECK,timeout=70)
r=t.host('forge',WORKER,{'apply':apply},timeout=1800)
post=t.host('arrakis',CHECK,timeout=70);assert pre==post
r['migration_snapshot_unchanged']=True
path=ROOT/('backup-retention-result.json' if apply else 'backup-retention-preview.json')
path.write_text(json.dumps(r,indent=2)+'\n');path.chmod(0o600)
print(json.dumps(r))
