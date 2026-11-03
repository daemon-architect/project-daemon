"""Correlate missing boot paths with completed native kernel removals; no commands or config values exported."""
import collections,json,pathlib,re,sqlite3,time

def correlate(paths,items):
 if not isinstance(paths,list) or len(paths)>20000 or not isinstance(items,list) or len(items)>3000:raise ValueError('Unbounded history input')
 eligible=[]
 for x in items:
  if x.get('name')!='kernel-core' or x.get('action_name') not in ['REMOVE','OBSOLETED'] or type(x.get('transaction_state')) is not int or type(x.get('item_state')) is not int or x['transaction_state']!=1 or x['item_state']!=1:continue
  if any(not isinstance(x.get(k),str) or not re.fullmatch('[A-Za-z0-9._+~-]{1,128}',x[k]) for k in ['version','release','arch']):raise ValueError('Invalid package identity')
  eligible.append(x['version']+'-'+x['release']+'.'+x['arch'])
 matched=0;versions=collections.Counter()
 for path in paths:
  if not isinstance(path,str) or not path.startswith('/boot/') or len(path)>4096 or '\x00' in path or any(p in ['.','..'] for p in path.split('/')):raise ValueError('Invalid boot path')
  suffix=r'\.conf$' if path.startswith('/boot/loader/entries/') else r'(?:kdump)?(?:\.(?:img|xz|hmac))?$'
  hits=[v for v in set(eligible) if re.search(re.escape(v)+suffix,path)]
  if len(hits)==1:matched+=1;versions[hits[0]]+=1
 return {'missing_boot_paths':len(paths),'matching_completed_kernel_removals':matched,'unattributed_boot_paths':len(paths)-matched,'matched_versions':dict(versions),'baseline_accepted':False,'limit':'Path/version correlation with completed local RPM transactions; not an isolated restore test or authorization for other file changes.'}

def main():
 import libdnf.transaction as trans
 labels={getattr(trans,k):k.removeprefix('TransactionItemAction_') for k in dir(trans) if k.startswith('TransactionItemAction_') and type(getattr(trans,k)) is int}
 db=sqlite3.connect('file:/var/lib/dnf/history.sqlite?mode=ro',uri=True)
 try:
  query="select r.name,r.version,r.release,r.arch,ti.action,ti.state,t.state from rpm r join trans_item ti on ti.item_id=r.item_id join trans t on t.id=ti.trans_id where r.name='kernel-core' order by t.id desc limit 3000"
  rows=[dict(zip(['name','version','release','arch','action','item_state','transaction_state'],x)) for x in db.execute(query)]
 finally:db.close()
 for row in rows:row['action_name']=labels.get(row.pop('action'),'unknown')
 data=json.loads(pathlib.Path('/var/lib/daemon/integrity/triage-details.json').read_text());paths=[r['path'] for r in data['entries'] if r['classification']=='unowned_or_multiple_owners' and r['path'].startswith('/boot/') and not pathlib.Path(r['path']).exists()];out=correlate(paths,rows);out.update(available=True,observed_at=time.time(),state='attributed_kernel_retirement' if out['unattributed_boot_paths']==0 else 'review_required',issues=[],source_aide_report=data['summary']['report_date']);print(json.dumps(out))
if __name__=='__main__':main()
