import json,subprocess,os,re,collections,time,sys
options=json.load(sys.stdin);apply=options['apply'];base='/nodes/'+options['node']+'/storage/'+options['storage']
def get(path,*args):return json.loads(subprocess.check_output(['pvesh','get',path,*args,'--output-format','json'],text=True,stderr=subprocess.PIPE,timeout=120))
def idle():
 tasks=get('/nodes/'+options['node']+'/tasks','--source','active')
 assert not any(x.get('type') in ['vzdump','qmrestore','vzrestore','imgcopy','vzdump-prune'] for x in tasks),'Concurrent storage operation'
def inventory():
 return {x['volid']:x for x in get(base+'/content','--content','backup')}
def good(v):
 name=v['volid'].split('/',1)[1]
 if not re.fullmatch(r'vzdump-(qemu|lxc)-\d+-[0-9_:-]+\.(vma|tar)\.(zst|gz|lzo)',name):return False
 p=(options['dump_directory'].rstrip('/')+'/')+name
 if os.path.islink(p) or not os.path.isfile(p) or v['size']<=1048576:return False
 log=re.sub(r'\.(vma|tar)\.(zst|gz|lzo)$','',p)+'.log'
 if not os.path.isfile(log):return False
 with open(log,errors='replace') as f:txt=f.read()[-65536:]
 return bool(re.search(r'Finished Backup of VM|TASK OK',txt)) and not bool(re.search(r'TASK ERROR|Backup failed',txt))
def protected(v):
 # Inspect notes locally only; never export note text.
 return bool(re.search(r'baseline|sealed|recovery|restore|migration|protect',v.get('notes',''),re.I)) or os.path.exists((options['dump_directory'].rstrip('/')+'/')+v['volid'].split('/',1)[1]+'.protected')
idle();before=inventory();rows=get(base+'/prunebackups','--prune-backups','keep-last=5');groups=collections.defaultdict(list)
for r in rows:groups[r['vmid']].append(r)
result={'observed_at':time.time(),'apply':apply,'policy':'five newest successful backups per VM; preserve protected/baseline groups and unindexed archives','groups':[],'deleted':0,'removed_logical_bytes':0,'snapshots_modified':False}
for vm,rs in sorted(groups.items()):
 if int(vm) not in set(options['vmids']):continue
 remove=[r for r in rs if r['mark']=='remove'];keep=[r for r in rs if r['mark']!='remove']
 if not remove:continue
 entry={'vmid':vm,'candidate_count':len(remove)}
 if sum(good(before[r['volid']]) for r in keep)<5:
  entry['state']='SKIPPED_INSUFFICIENT_SUCCESS_EVIDENCE';result['groups'].append(entry);continue
 if any(protected(before[r['volid']]) for r in remove):
  entry['state']='SKIPPED_PROTECTED_RECOVERY_REFERENCE';result['groups'].append(entry);continue
 if not all(good(before[r['volid']]) for r in remove):
  entry['state']='SKIPPED_UNCERTAIN_ARCHIVES';result['groups'].append(entry);continue
 entry['candidate_bytes']=sum(before[r['volid']]['size'] for r in remove)
 if not apply:entry['state']='ELIGIBLE';result['groups'].append(entry);continue
 idle()
 current=get(base+'/prunebackups','--prune-backups','keep-last=5','--vmid',str(vm))
 assert {(x['volid'],x['mark']) for x in current}=={(x['volid'],x['mark']) for x in rs},'Inventory changed'
 # Native API respects archive protection and maintains sidecar metadata.
 subprocess.run(['pvesh','delete',base+'/prunebackups','--prune-backups','keep-last=5','--vmid',str(vm)],capture_output=True,check=True,timeout=120)
 after=inventory();retained=[v for v in after.values() if v.get('vmid')==vm]
 assert all(r['volid'] in after for r in keep),'Retained backup missing'
 assert sum(good(v) for v in retained)>=5,'Retained successful count below five'
 gone=[r for r in remove if r['volid'] not in after]
 assert len(gone)==len(remove),'Incomplete native prune'
 entry.update(state='PRUNED',remaining=len(retained),retained_success_evidence=sum(good(v) for v in retained))
 result['deleted']+=len(gone);result['removed_logical_bytes']+=entry['candidate_bytes'];result['groups'].append(entry)
 checkpoint=options['receipt_path']
 fd=os.open(checkpoint,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2)
final=inventory()
assert all(v in final for v in before if not any(g['vmid']==before[v].get('vmid') and g['state']=='PRUNED' for g in result['groups']))
result['remaining_archives']=len(final);result['limits']='Success log and size checks are not full restore tests. Held migration snapshot retains removed live-file blocks; no immediate physical-space reclaim claimed.'
print(json.dumps(result))
