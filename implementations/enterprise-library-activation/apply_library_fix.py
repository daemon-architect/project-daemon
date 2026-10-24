"""Exact signed Debian security-library update, with current recovery and health gates."""
import fcntl, hashlib, json, os, pathlib, subprocess, sys, time
PACKAGE='libbrotli1'
FIXED='1.1.0-2+deb13u1'
UNITS=['ssh','auditd','wazuh-agent','elastic-agent','ElasticEndpoint','qemu-guest-agent']

def run(args, timeout=45, **kwargs):
    return subprocess.run(args,capture_output=True,text=True,timeout=timeout,**kwargs)

def active(unit):
    return run(['systemctl','is-active','--quiet',unit]).returncode==0

def validate_plan(text):
    changes=[line.split()[1].split(':')[0] for line in text.splitlines() if line.startswith('Inst ')]
    removed=[line.split()[1] for line in text.splitlines() if line.startswith('Remv ')]
    assert changes==[PACKAGE] and not removed,'Unexpected package transaction'

def permitted_origin(origins):
    return any(o.trusted and o.origin=='Debian' and o.label=='Debian-Security' for o in origins)

def main(v):
    import apt
    assert os.geteuid()==0
    assert v['role'] in ('git','ops')
    backup=v['backup'];now=time.time()
    assert 0<=now-v['backup_checked_at']<600
    assert backup['archive_exists'] and backup['completed_log'] and 0<=backup['age_seconds']<48*3600
    assert all(active(u) for u in UNITS),'Required service unavailable'
    assert not any(active(u) for u in ['apt-daily.service','apt-daily-upgrade.service']),'Native package cycle active'
    assert not pathlib.Path('/etc/daemon/update-maintenance').exists()
    assert not run(['dpkg','--audit']).stdout.strip()
    assert PACKAGE not in run(['apt-mark','showhold']).stdout.split()
    assert run(['/usr/sbin/sshd','-t']).returncode==0
    boot=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text()
    auth=hashlib.sha256(run(['/usr/sbin/sshd','-T']).stdout.encode()).hexdigest()
    root=pathlib.Path('/var/lib/daemon/security-hardening')/('library-'+str(time.time_ns()))
    root.mkdir(parents=True,mode=0o700)
    result={'role':v['role'],'started_at':time.time(),'package':PACKAGE,'fixed_version':FIXED,'state':'preflight',
            'backup_age_seconds':backup['age_seconds'],'reboot_performed':False}
    def save():
        p=root/'result.json';p.write_text(json.dumps(result,indent=2));p.chmod(0o600)
    def logged(args,name,timeout=180):
        with (root/(name+'.log')).open('w') as out:
            p=subprocess.run(args,stdout=out,stderr=subprocess.STDOUT,timeout=timeout,
                             env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
        assert p.returncode==0,name+' failed; inspect protected log'
    save()
    try:
        logged(['apt-get','update','-o','APT::Update::Error-Mode=any'],'metadata')
        cache=apt.Cache();p=cache[PACKAGE]
        assert p.is_installed and p.candidate.version==FIXED
        assert permitted_origin(p.candidate.origins),'Candidate lacks trusted Debian security origin'
        result['installed_before']=p.installed.version
        if p.installed.version==FIXED:
            result.update(state='already_fixed',completed_at=time.time());save();return result
        assert p.installed.version=='1.1.0-2+b7','Unexpected installed version'
        simulation=run(['apt-get','--simulate','--no-remove','--only-upgrade','install',PACKAGE+'='+FIXED],80)
        assert simulation.returncode==0;validate_plan(simulation.stdout)
        (root/'simulation.txt').write_text(simulation.stdout)
        # Native APT verifies repository signatures and archive hashes. No new repository is added.
        logged(['apt-get','-y','--download-only','--no-remove','--only-upgrade','install',PACKAGE+'='+FIXED],'download')
        archives=list(pathlib.Path('/var/cache/apt/archives').glob(PACKAGE+'_'+FIXED+'_*.deb'))
        assert len(archives)==1,'Expected verified archive missing'
        archive=archives[0]
        result['archive_sha256']=hashlib.sha256(archive.read_bytes()).hexdigest()
        # Preserve a native package/architecture inventory; actual recovery uses the verified VM archive.
        (root/'packages-before.txt').write_text(run(['dpkg-query','-W','-f=${binary:Package}\t${Version}\n']).stdout)
        logged(['apt-get','-y','--no-remove','--only-upgrade','-o','Dpkg::Options::=--force-confold','install',PACKAGE+'='+FIXED],'installation')
        installed=run(['dpkg-query','-W','-f=${Version}',PACKAGE]).stdout.strip();assert installed==FIXED
        assert not run(['dpkg','--audit']).stdout.strip()
        assert all(active(u) for u in UNITS)
        assert run(['/usr/sbin/sshd','-t']).returncode==0
        assert hashlib.sha256(run(['/usr/sbin/sshd','-T']).stdout.encode()).hexdigest()==auth
        assert pathlib.Path('/proc/sys/kernel/random/boot_id').read_text()==boot
        run(['logger','-p','authpriv.notice','-t','daemon-library-maintenance',v['role']+': signed '+PACKAGE+' security update verified'])
        result.update(state='verified',installed_after=installed,completed_at=time.time(),services_active=True,
                      ssh_effective_policy_unchanged=True,boot_identity_unchanged=True,
                      recovery='Verified recent whole-guest archive retained; no automatic package downgrade claimed')
        save();return result
    except Exception as e:
        result.update(state='failed',error_type=type(e).__name__,completed_at=time.time());save();raise

if __name__=='__main__':
    os.umask(0o077)
    print(json.dumps(main(json.load(sys.stdin))))
