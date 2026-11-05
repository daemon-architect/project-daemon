"""One-host signed Enterprise security transaction; activation remains separate.

No repository additions, authentication changes, agent disablement or finding suppression.
Invoked with a recent recovery receipt over the established management path.
"""
import contextlib,fcntl,hashlib,json,os,pathlib,re,subprocess,sys,time

def run(args,timeout=30):
    return subprocess.run(args,capture_output=True,text=True,timeout=timeout)
def active(unit):return run(['systemctl','is-active','--quiet',unit]).returncode==0
def validate_apt_plan(text,expected):
    assert not any(x.startswith('Remv ') for x in text.splitlines()),'Removal not allowed'
    installed={x.split()[1].split(':')[0] for x in text.splitlines() if x.startswith('Inst ')}
    assert installed==set(expected),'Unexpected APT transaction'
def validate_dnf_plan(installs,removes,running):
    assert all(x['repo'] in ('baseos','appstream') for x in installs),'Unexpected source'
    updated={x['name'] for x in installs}
    for x in removes:
        assert x['name'] in updated or x['name'].startswith('kernel-') or x['name']=='kernel','Unexpected removal'
        if x['name'] in ('kernel','kernel-core','kernel-modules','kernel-modules-core','kernel-modules-extra'):
            assert x['version']+'.'+x['arch']!=running,'Running kernel removal forbidden'

def apply(v):
    assert os.geteuid()==0,'Root privilege required'
    assert v['distribution'] in ('debian','rocky'),'Unapproved distribution'
    assert -5<=time.time()-v['backup_checked_at']<600,'Recovery receipt stale or clock differs by more than five seconds'
    if v['backup'].get('recovery_kind')=='encrypted_config':
        assert v['backup']['success'] and v['backup']['encrypted']
        assert v['backup']['archive_integrity_verified'] and v['backup']['decryption_verified'] and v['backup']['off_host_verified']
        assert v['backup']['age_seconds']<600
    else:
        assert v['backup']['completed_log'] and v['backup']['archive_bytes']>1024*1024 and v['backup']['age_seconds']<48*3600
    for name in ['apt-daily.service','apt-daily-upgrade.service','dnf-automatic.service','daemon-enterprise-security-update.service']:
        assert not active(name),'Another updater is active'
    permit=pathlib.Path('/usr/local/sbin/daemon-update-permit')
    if permit.exists():assert run([str(permit)]).returncode==0,'Native maintenance gate not ready'
    assert not pathlib.Path('/etc/daemon/update-maintenance').exists()
    root=pathlib.Path('/var/lib/daemon/security-hardening')/('critical-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700)
    result={'state':'preflight','started_at':time.time(),'role':v['role'],'distribution':v['distribution'],'reboot_performed':False}
    boot=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text();kernel=os.uname().release
    ssh_before=run(['/usr/sbin/sshd','-T']);assert ssh_before.returncode==0
    policy=hashlib.sha256(ssh_before.stdout.encode()).hexdigest()
    units=['ssh' if v['distribution']=='debian' else 'sshd','rsyslog','auditd','wazuh-agent','elastic-agent','qemu-guest-agent']+v.get('services',[])
    required=[u for u in units if active(u)]
    def save():
        result['observed_at']=time.time();p=root/'receipt.json';p.write_text(json.dumps(result,indent=2));p.chmod(0o600)
    def logged(args,name,timeout=900):
        with (root/(name+'.log')).open('w') as log:
            p=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=timeout,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
        assert p.returncode==0,name+' failed; protected host log retained'
    save()
    try:
        if v['distribution']=='debian':
            import apt
            assert not run(['dpkg','--audit']).stdout.strip()
            cache=apt.Cache();names=[p.name for p in cache if p.is_installed and p.is_upgradable and p.name in ['apt','apt-utils','apt-transport-https','libapt-pkg7.0']]
            assert not (set(names)&set(run(['apt-mark','showhold']).stdout.splitlines()))
            versions={n:cache[n].candidate.version for n in names}
            assert all(any(o.trusted and o.origin=='Debian' and o.label=='Debian-Security' for o in cache[n].candidate.origins) for n in names),'Untrusted/nonsecurity origin'
            exact=[n+'='+versions[n] for n in names];result['planned']=versions
            if exact:
                q=run(['apt-get','--simulate','--no-remove','--only-upgrade','install',*exact],60);assert q.returncode==0;validate_apt_plan(q.stdout,names);(root/'plan.txt').write_text(q.stdout)
                logged(['apt-get','-y','--download-only','--no-remove','--only-upgrade','install',*exact],'download')
                result['archive_sha256']={}
                for n in names:
                    candidate=cache[n].candidate
                    archive=pathlib.Path('/var/cache/apt/archives')/pathlib.Path(candidate.filename).name
                    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
                    assert digest==candidate.record['SHA256'],'Archive differs from trusted signed index'
                    result['archive_sha256'][n]=digest
                logged(['apt-get','-y','--no-remove','--only-upgrade','-o','Dpkg::Options::=--force-confold','install',*exact],'installation')
                cache=apt.Cache();assert all(cache[n].installed.version==version for n,version in versions.items())
            assert not run(['dpkg','--audit']).stdout.strip()
        else:
            import dnf
            with dnf.Base() as base:
                base.conf.read();base.conf.substitutions['releasever']=dnf.rpm.detect_releasever(base.conf.installroot);base.conf.substitutions.update_from_etc(base.conf.installroot,base.conf.varsdir);base.conf.gpgcheck=True;base.conf.sslverify=True;base.conf.installonly_limit=3;base.read_all_repos()
                for repo in base.repos.values():
                    if repo.id in ('baseos','appstream'):
                        repo.enable();assert repo.gpgcheck and repo.sslverify
                    else:repo.disable()
                base.fill_sack()
                kernel_names=['kernel','kernel-core','kernel-modules','kernel-modules-core','kernel-modules-extra','kernel-tools','kernel-tools-libs']
                fixed=v['fixed_kernel']
                assert fixed in ('6.12.0-211.72.1.el10_2','5.14.0-687.64.1.el9_8')
                present={p.name for p in base.sack.query().installed()}
                for name in kernel_names:
                    if name in present:base.install(name+'-'+fixed+'.x86_64')
                base.resolve()
                def row(p):return {'name':p.name,'version':p.version+'-'+p.release,'arch':p.arch,'repo':p.reponame}
                installs=[row(x) for x in base.transaction.install_set];removes=[row(x) for x in base.transaction.remove_set];validate_dnf_plan(installs,removes,kernel)
                assert all(x['name'] in kernel_names and x['version']==fixed for x in installs),'Only the critical kernel fix is allowed'
                result['planned']=installs;result['removals']=removes;save()
            if installs:
                logged(['dnf','-y','--setopt=gpgcheck=1','--setopt=sslverify=1','--setopt=installonly_limit=3','--disablerepo=*','--enablerepo=baseos','--enablerepo=appstream','install',*[x['name']+'-'+x['version']+'.'+x['arch'] for x in installs]],'installation',1200)
                rows=run(['rpm','-qa','--qf','%{NAME}\t%{VERSION}-%{RELEASE}\n']).stdout.splitlines()
                assert all(x['name']+'\t'+x['version'] in rows for x in installs),'Planned package not installed'
        assert pathlib.Path('/proc/sys/kernel/random/boot_id').read_text()==boot and os.uname().release==kernel
        assert run(['/usr/sbin/sshd','-t']).returncode==0
        assert hashlib.sha256(run(['/usr/sbin/sshd','-T']).stdout.encode()).hexdigest()==policy
        assert all(active(u) for u in required),'Service changed; investigate before continuing'
        result.update(state='installed_verified',completed_at=time.time(),running_kernel=kernel,ssh_policy_unchanged=True,required_services_active=True,activation_pending=v['distribution']=='rocky' and bool(result['planned']))
    except Exception as e:
        result.update(state='failed',error_type=type(e).__name__,completed_at=time.time());save();print(json.dumps(result));raise
    save();return result

if __name__=='__main__':
    os.umask(0o077)
    with open('/run/daemon-critical-updates.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(json.dumps(apply(json.load(sys.stdin))))
