import pathlib,json,os,grp,fcntl,time
from proton_profile import parse,ProfileValidationError
ROOT=pathlib.Path('/var/lib/phoenix-proton-profiles')
def main():
 with (ROOT/'worker.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for p in sorted((ROOT/'incoming').glob('*.json'))[:20]:
   if len(p.stem)!=32 or any(c not in '0123456789abcdef' for c in p.stem):continue
   meta={'id':p.stem,'status':'rejected','observed_at':time.time()}
   try:
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd) as f:
     raw=f.read(12001)
     if len(raw)>12000:raise ValueError()
     v=json.loads(raw)
    data=parse(v['configuration'],v['label']);dest=ROOT/'private'/(p.stem+'.json')
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(data,f)
    meta.update(data['metadata']);meta['activation_available']=False
   except ProfileValidationError as e:meta['message']=str(e)
   except Exception:meta['message']='Profile rejected during protected staging.'
   finally:p.unlink(missing_ok=True)
   out=ROOT/'public'/(p.stem+'.json');tmp=out.with_suffix('.new');tmp.write_text(json.dumps(meta));os.chown(tmp,0,grp.getgrnam('phoenix-web').gr_gid);tmp.chmod(0o640);tmp.replace(out)
if __name__=='__main__':main()
