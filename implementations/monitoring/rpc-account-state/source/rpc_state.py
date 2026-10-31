"""Provision only the locked RPC account's missing local state directory.

No account, authentication, RPC activation or integrity-baseline change exists.
The persistent rule is an operator policy; it is not claimed as an RPM-owned file.
"""
import argparse,grp,hashlib,json,os,pathlib,pwd,stat,subprocess,tempfile,time
STATE_DIR=pathlib.Path('/var/lib/rpcbind')
RULE=pathlib.Path('/etc/tmpfiles.d/daemon-rpcbind-state.conf')
CONTENT='# Local RPC account state; does not enable rpcbind or its socket.\nd /var/lib/rpcbind 0700 rpc rpc - -\n'
class UnsafeState(ValueError):pass

def guard(f):
    required={'uid':32,'gid':32,'group_id':32,'home':str(STATE_DIR),'locked':True,'noninteractive':True,'local_filesystem':True,'parents_safe':True,'mount_entry':False,'package_installed':True}
    for key,value in required.items():
        if type(f.get(key)) is not type(value) or f.get(key)!=value:raise UnsafeState('precondition_'+key)
    if f.get('rpc_units_disabled') is not True:raise UnsafeState('rpc_activation_changed')
    if f.get('directory_state') not in {'missing','compliant'}:raise UnsafeState('existing_directory_not_compliant')
    if f.get('rule_state') not in {'missing','matches'}:raise UnsafeState('existing_rule_differs')
    return f['directory_state']=='missing' or f['rule_state']=='missing'

def call(args):
    return subprocess.run(args,capture_output=True,text=True,timeout=15,env={**os.environ,'LC_ALL':'C'})

def activation():
    out={}
    for name in ['rpcbind.service','rpcbind.socket']:
        p=call(['systemctl','show',name,'-p','LoadState','-p','ActiveState','-p','UnitFileState'])
        if p.returncode:raise UnsafeState('activation_inspection_unavailable')
        out[name]=dict(line.split('=',1) for line in p.stdout.splitlines() if '=' in line)
    return out

def facts():
    u=pwd.getpwnam('rpc');g=grp.getgrnam('rpc');p=call(['passwd','-S','rpc']);columns=p.stdout.split()
    parents=[]
    for path in [pathlib.Path('/'),pathlib.Path('/var'),STATE_DIR.parent,RULE.parent]:
        s=path.lstat();parents.append(stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022)
    fs=call(['findmnt','-J','-T',str(STATE_DIR.parent),'-o','FSTYPE'])
    filesystem=json.loads(fs.stdout)['filesystems'][0]['fstype'] if fs.returncode==0 else None
    mounted=call(['findmnt','--fstab','--mountpoint',str(STATE_DIR),'--noheadings','--output','TARGET'])
    if mounted.returncode not in [0,1]:raise UnsafeState('mount_policy_unavailable')
    units=activation();directory='missing'
    try:
        s=STATE_DIR.lstat();directory='compliant' if stat.S_ISDIR(s.st_mode) and s.st_uid==32 and s.st_gid==32 and stat.S_IMODE(s.st_mode)==0o700 else 'unsafe'
    except FileNotFoundError:pass
    rule='missing'
    try:
        s=RULE.lstat();rule='matches' if stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022 and RULE.read_text()==CONTENT else 'differs'
    except FileNotFoundError:pass
    return {'uid':u.pw_uid,'gid':u.pw_gid,'group_id':g.gr_gid,'home':u.pw_dir,'locked':p.returncode==0 and len(columns)>1 and columns[1] in ['L','LK'],'noninteractive':u.pw_shell in ['/sbin/nologin','/usr/sbin/nologin','/bin/false'],'local_filesystem':filesystem in ['xfs','ext4','btrfs','zfs'],'parents_safe':all(parents),'mount_entry':mounted.returncode==0,'package_installed':call(['rpm','-q','--quiet','rpcbind']).returncode==0,'rpc_units_disabled':all(v.get('LoadState')=='loaded' and v.get('ActiveState')=='inactive' and v.get('UnitFileState')=='disabled' for v in units.values()),'directory_state':directory,'rule_state':rule,'units':units}

def reconcile(apply=False):
    before=facts();needed=guard(before);out={'observed_at':time.time(),'apply':apply,'changes_needed':needed,'directory':str(STATE_DIR),'rule':str(RULE),'authentication_changed':False,'rpc_enabled':False}
    if not apply or not needed:return dict(out,state='plan' if not apply else 'compliant')
    if os.geteuid()!=0:raise UnsafeState('root_required')
    db=pathlib.Path('/var/lib/aide/aide.daemon.db.gz');baseline=hashlib.sha256(db.read_bytes()).hexdigest()
    cp=pathlib.Path('/var/backups/daemon')/('rpc-state-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
    (cp/'facts-before.json').write_text(json.dumps(before,indent=2))
    if before['rule_state']=='matches':(cp/'rule.original').write_bytes(RULE.read_bytes())
    guard(facts())
    if before['rule_state']=='missing':
        with tempfile.NamedTemporaryFile(dir=RULE.parent,prefix='.daemon-rpc-state-',delete=False) as f:
            f.write(CONTENT.encode());tmp=pathlib.Path(f.name)
        tmp.chmod(0o644);os.chown(tmp,0,0)
        try:os.link(tmp,RULE,follow_symlinks=False)
        except FileExistsError:raise UnsafeState('rule_appeared_during_review')
        finally:tmp.unlink()
    p=call(['systemd-tmpfiles','--create','--prefix='+str(STATE_DIR),str(RULE)])
    if p.returncode:raise UnsafeState('native_tmpfiles_failed')
    p=call(['restorecon','-F',str(STATE_DIR)])
    if p.returncode:raise UnsafeState('native_label_restore_failed')
    if call(['matchpathcon','-V',str(STATE_DIR)]).returncode:raise UnsafeState('native_label_validation_failed')
    after=facts();guard(after)
    if after['directory_state']!='compliant' or after['rule_state']!='matches':raise UnsafeState('postcondition_incomplete')
    if after['units']!=before['units']:raise UnsafeState('rpc_activation_drift')
    if hashlib.sha256(db.read_bytes()).hexdigest()!=baseline:raise UnsafeState('baseline_changed')
    account_fields=['uid','gid','group_id','home','locked','noninteractive']
    if any(before[k]!=after[k] for k in account_fields):raise UnsafeState('account_metadata_changed')
    check=call(['pwck','-r']);receipt=dict(out,state='reconciled',baseline_unchanged=True,account_metadata_unchanged=True,rpc_activation_unchanged=True,pwck_exit=check.returncode,selinux_label_valid=True,checkpoint=str(cp))
    (cp/'receipt.json').write_text(json.dumps(receipt,indent=2));return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');a=p.parse_args()
    try:print(json.dumps(reconcile(a.apply)))
    except UnsafeState as error:print(json.dumps({'state':'stopped','reason':str(error)}));raise SystemExit(1)
