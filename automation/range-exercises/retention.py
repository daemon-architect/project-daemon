"""Bound only exercise-owned receipts; never traverse unrelated storage."""
import pathlib,time

def maintain(root, folders=('',), days=7, audit_bytes=4194304, archives=3):
 root=pathlib.Path(root);cutoff=time.time()-days*86400;removed=0
 for folder in folders:
  for p in (root/folder).glob('*.json'):
   if p.is_symlink() or not p.is_file():continue
   # Only UUID-named exercise receipts qualify for expiry.
   if len(p.stem)!=32 or any(c not in '0123456789abcdef' for c in p.stem):continue
   if p.stat().st_mtime<cutoff:p.unlink();removed+=1
 audit=root/'audit.jsonl'
 if audit.is_file() and not audit.is_symlink() and audit.stat().st_size>=audit_bytes:
  last=root/('audit.jsonl.'+str(archives));last.unlink(missing_ok=True)
  for i in range(archives-1,0,-1):
   old=root/('audit.jsonl.'+str(i))
   if old.exists():old.replace(root/('audit.jsonl.'+str(i+1)))
  audit.replace(root/'audit.jsonl.1')
 return removed
