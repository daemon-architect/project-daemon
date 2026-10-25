#!/usr/bin/env python3
"""Exact retired-root-template native prune; preserve five successful archives and NAS snapshot fallback."""
import json,sys,subprocess,time,re,os,hashlib
from pathlib import Path
TARGETS={1000:('DAEMON-CA-ROOT-T','')}
BASE='/nodes/forge-01/storage/BACKUP'
def get(path,*args):return json.loads(subprocess.check_output(['pvesh','get',path,*args,'--output-format','json'],text=True,stderr=subprocess.PIPE,timeout=90))
def inventory():return {x['volid']:x for x in get(BASE+'/content','--content','backup')}
def idle():
 for node in get('/nodes'):
  assert not any(x.get('type') in ['vzdump','qmrestore','vzrestore','imgcopy','vzdump-prune'] for x in get('/nodes/'+node['node']+'/tasks','--source','active')),'Concurrent storage work'
def path(row):
 name=row['volid'].split('/',1)[1]
 assert re.fullmatch(r'vzdump-qemu-\d+-[0-9_:-]+\.vma\.(zst|gz|lzo)',name)
 return Path('/mnt/pve/BACKUP/dump')/name
def good(row):
 p=path(row);assert p.is_file() and not p.is_symlink() and p.stat().st_size==row['size'] and row['size']>1048576
 log=Path(re.sub(r'\.vma\.(zst|gz|lzo)$','',str(p))+'.log');s=log.read_text(errors='replace')[-65536:]
 assert re.search(r'Finished Backup of VM|TASK OK',s) and not re.search(r'TASK ERROR|Backup failed',s)
def note_allowed(note,names):return note.strip() in names
def validate_fallback(report,snapshot,manifest,now):
 assert report['verified'] and report['snapshot']==snapshot and 0<=now-report['observed_at']<300
 assert hashlib.sha256(json.dumps(sorted(manifest,key=lambda x:x['file']),sort_keys=True).encode()).hexdigest()==report['manifest_sha256']
def validate_variants(all_versions,kept_versions):
 assert all_versions and all_versions==kept_versions,'Removing sole copy of configuration variant'
def main(v):
 assert v['gate']['state']=='RECOVERY_METADATA_VERIFIED' and v['gate']['scheduled_state']=='PASS'
 assert 0<=time.time()-v['gate']['observed_at']<600
 snap=v['gate']['expected_snapshot'];assert re.fullmatch(r'auto-\d{4}-\d\d-\d\d_\d\d-\d\d',snap)
 idle();before=inventory();groups=[]
 # Review every target before making any changes.
 for vm,names in TARGETS.items():
  assert not any(x.get('vmid')==vm for x in get('/cluster/resources','--type','vm')),'VM ID reused; abort'
  rows=get(BASE+'/prunebackups','--prune-backups','keep-last=5','--vmid',str(vm));keep=[x for x in rows if x['mark']!='remove'];remove=[x for x in rows if x['mark']=='remove']
  assert len(keep)==5 and len(remove)==2,'Inventory changed; new review needed'
  variants=set();retained_variants=set()
  for x in keep+remove:
   good(before[x['volid']]);raw=subprocess.check_output(['pvesm','extractconfig',x['volid']],stderr=subprocess.PIPE,timeout=45)
   cfg=dict(l.split(': ',1) for l in raw.decode().splitlines() if ': ' in l)
   assert cfg.get('name')==names[0] and cfg.get('template')=='1'
   digest=hashlib.sha256(raw).hexdigest();variants.add(digest)
   if x in keep:retained_variants.add(digest)
  validate_variants(variants,retained_variants)
  for x in remove:
   r=before[x['volid']];p=path(r)
   assert not r.get('protected') and not Path(str(p)+'.protected').exists()
   assert note_allowed(r.get('notes',''),names),'Additional archive notes require review'

  groups.append({'vmid':vm,'keep':keep,'remove':remove})
 manifest=sorted([{'file':path(before[x['volid']]).name,'size':before[x['volid']]['size']} for g in groups for x in g['remove']],key=lambda x:x['file'])
 validate_fallback(v['fallback'],snap,manifest,time.time())
 candidates={x['file'] for x in manifest}
 checked=0
 for root in ['/usr/local/sbin','/etc/systemd/system','/etc/cron.d']:
  for p in Path(root).rglob('*'):
   if not p.is_file() or p.is_symlink() or p.stat().st_size>2097152:continue
   try:s=p.read_text()
   except UnicodeError:continue
   assert not any(name in s for name in candidates),'Active automation references archive'
   checked+=1
 result={'observed_at':time.time(),'apply':v.get('apply',False),'groups':[],'deleted':0,'logical_bytes_removed':0,'automation_files_checked':checked,'snapshot_fallback_verified':True,'physical_reclamation_claimed':False}
 for g in groups:
  vm=g['vmid'];count=len(g['remove']);size=sum(before[x['volid']]['size'] for x in g['remove'])
  if v.get('apply'):
   idle();assert not any(x.get('vmid')==vm for x in get('/cluster/resources','--type','vm')),'VM ID reused'
   current=get(BASE+'/prunebackups','--prune-backups','keep-last=5','--vmid',str(vm))
   assert {(x['volid'],x['mark']) for x in current}=={(x['volid'],x['mark']) for x in g['keep']+g['remove']}
   latest=inventory()
   for x in g['remove']:
    r=latest[x['volid']];assert not r.get('protected') and note_allowed(r.get('notes',''),TARGETS[vm]);assert r['size']==before[x['volid']]['size']
   subprocess.run(['pvesh','delete',BASE+'/prunebackups','--prune-backups','keep-last=5','--vmid',str(vm)],capture_output=True,check=True,timeout=180)
   after=inventory();assert all(x['volid'] in after for x in g['keep']);assert all(x['volid'] not in after for x in g['remove'])
   for x in g['keep']:good(after[x['volid']])
   result['deleted']+=count;result['logical_bytes_removed']+=size
  result['groups'].append({'vmid':vm,'retained_successful':5,'candidates':count,'candidate_bytes':size})
  if v.get('apply'):
   p=Path('/root/daemon-template-prune-receipt.json');p.write_text(json.dumps(result,indent=2));p.chmod(0o600)
 after=inventory();allowed={x['volid'] for g in groups for x in g['remove']}
 assert all(k in after for k in before if k not in allowed)
 return result
if __name__=='__main__':
 os.umask(0o077)
 print(json.dumps(main(json.load(sys.stdin))))
