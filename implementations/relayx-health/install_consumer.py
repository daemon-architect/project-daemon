#!/usr/bin/env python3
"""Install the RelayX health parser on the exact reviewed controller baseline."""
import ast,hashlib,json,os,pathlib,shutil,stat,subprocess,time
BASELINE='d2910ae9afc0aad16dfffa66d5cf12ed4142cc4835e2ee03847ed870e8ec47da'
TARGET=pathlib.Path('/usr/local/sbin/daemon-defense-health')
HELPER=pathlib.Path('/usr/local/lib/daemon/relayx_health_evidence.py')
ROOT=pathlib.Path(__file__).resolve().parent

def sha(v):return hashlib.sha256(v).hexdigest()
def atomic(path,data,mode):
    p=path.with_name(path.name+'.pending-'+str(time.time_ns()))
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(p,mode);os.replace(p,path)
    finally:
        if p.exists():p.unlink()

def main():
    assert os.geteuid()==0,'Run locally as root on the reviewed controller'
    assert TARGET.is_file() and not TARGET.is_symlink() and TARGET.stat().st_uid==0
    original=TARGET.read_bytes();assert sha(original)==BASELINE,'Collector changed; review first'
    assert HELPER.parent.is_dir() and HELPER.parent.stat().st_uid==0
    assert not HELPER.exists() and not HELPER.is_symlink(),'Helper already exists; review upgrade'
    helper=(ROOT/'relayx_health_evidence.py').read_bytes();ast.parse(helper.decode())
    subprocess.run(['python3','-B',str(ROOT/'test_relayx_health_evidence.py')],cwd=ROOT,check=True,capture_output=True)
    source=original.decode();line=next(l for l in source.splitlines() if l.startswith('import datetime,'))
    source=source.replace(line,line+"\nimport sys\nsys.path.insert(0,'/usr/local/lib/daemon')\nfrom relayx_health_evidence import assess as assess_relayx_health",1)
    old=next(l for l in source.splitlines() if "out['checks'].append({'id':'relay'" in l)
    source=source.replace(old,"  health=assess_relayx_health(r.get('message','') if r else '',age)\n  out['relay_health']=health\n  out['checks'].append({'id':'relay','name':'RelayX health logging','status':health['state'],'detail':health['detail']})",1)
    ast.parse(source);mode=stat.S_IMODE(TARGET.stat().st_mode)
    cp=pathlib.Path('/var/backups/daemon')/('relayx-health-evidence-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(TARGET,cp/'daemon-defense-health.before')
    meta={'original_sha256':sha(original),'installed_sha256':sha(source.encode()),'helper_sha256':sha(helper),'original_mode':mode,'installed_at':time.time()}
    try:
        atomic(HELPER,helper,0o644);atomic(TARGET,source.encode(),mode)
        subprocess.run(['python3','-B','-c',"import sys;sys.path.insert(0,'/usr/local/lib/daemon');from relayx_health_evidence import assess;assert assess('',1)['state']=='failed'"],check=True,capture_output=True)
        assert sha(TARGET.read_bytes())==meta['installed_sha256']
    except Exception:
        atomic(TARGET,original,mode)
        if HELPER.exists() and sha(HELPER.read_bytes())==sha(helper):HELPER.unlink()
        raise
    atomic(cp/'receipt.json',(json.dumps(meta,indent=2)+'\n').encode(),0o600)
    print(json.dumps({'installed':True,'checkpoint':str(cp),'collector_sha256':meta['installed_sha256'],'helper_sha256':meta['helper_sha256'],'service_or_timer_restarted':False}))
if __name__=='__main__':main()
