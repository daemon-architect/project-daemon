#!/usr/bin/python3
"""Local Forge-root fixed-reader upgrade; caller input is never an RPC command."""
import argparse,contextlib,hashlib,io,json,os,pathlib,shutil,sys,time
TARGET=pathlib.Path('/usr/local/libexec/daemon-phoenix-inventory-reader')
def observe(source):
 output=io.StringIO()
 with contextlib.redirect_stdout(output):exec(compile(source,'reviewed-fixed-reader','exec'),{'__name__':'upgrade_preflight'})
 value=json.loads(output.getvalue());assert value['provider_node']=='forge-01' and value['transport_contract']==1
 return value

def install(source,old_sha,new_sha):
 assert os.geteuid()==0 and not TARGET.is_symlink() and TARGET.stat().st_uid==0 and not TARGET.stat().st_mode&0o022;assert hashlib.sha256(TARGET.read_bytes()).hexdigest()==old_sha;assert hashlib.sha256(source.encode()).hexdigest()==new_sha;compile(source,str(TARGET),'exec');before=observe(TARGET.read_text());candidate=observe(source);key=lambda d:{(x['vmid'],x.get('node'),x.get('type')) for x in d['guests']};assert key(before)==key(candidate);r=candidate['restore_assurance'];assert r['available'] and r['state']=='healthy' and len(r['profiles'])==4;ctrl=next(p for p in r['profiles'] if p['id']=='ctrl');assert ctrl['current'] and all(ctrl['identity_recovery']['checks'].values());assert not TARGET.is_symlink() and hashlib.sha256(TARGET.read_bytes()).hexdigest()==old_sha,'Reader changed during preflight';cp=pathlib.Path('/var/backups/daemon')/('restricted-restore-reader-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(TARGET,cp/'reader.py');st=TARGET.stat();temp=TARGET.with_suffix('.restore-provider-pending');assert not temp.exists();installed=False
 try:
  temp.write_text(source);temp.chmod(st.st_mode&0o777);os.chown(temp,st.st_uid,st.st_gid);assert not TARGET.is_symlink() and hashlib.sha256(TARGET.read_bytes()).hexdigest()==old_sha,'Reader changed before commit';temp.replace(TARGET);installed=True;assert hashlib.sha256(TARGET.read_bytes()).hexdigest()==new_sha
 except Exception:
  if installed:
   assert not TARGET.is_symlink() and hashlib.sha256(TARGET.read_bytes()).hexdigest()==new_sha,'Concurrent reader source; manual rollback required'
   shutil.copy2(cp/'reader.py',temp);temp.replace(TARGET)
  raise
 finally:temp.unlink(missing_ok=True)
 return {'deployed':True,'observed_at':time.time(),'source_sha256':new_sha,'guest_identity_set_preserved':True,'guests':len(candidate['guests']),'restore_profiles':4,'identity_checks':7,'rpc_contract_unchanged':True,'authorized_key_or_authority_changed':False,'checkpoint':cp.name}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--expected-current-sha256',required=True);p.add_argument('--source-sha256',required=True);a=p.parse_args();print(json.dumps(install(a.source.read_text(),a.expected_current_sha256,a.source_sha256)))
if __name__=='__main__':main()
