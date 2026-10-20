"""Explicit, checkpointed client maintenance. No forced guest stop or forced unmount."""
import json, pathlib, subprocess, sys, time, os
B=pathlib.Path('/var/lib/daemon/arrakis-cutover');os.umask(0o077)
def run(*args, timeout=60):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if p.returncode:raise RuntimeError('Client command failed: '+str(args[0])+' '+str(args[1])+' exit='+str(p.returncode))
    return p.stdout.strip()
def unmount(target):
    # Guest shutdown can briefly leave shared-filesystem helpers tearing down.
    # Retry only a busy mount; never lazy/force unmount or kill its consumers.
    for attempt in range(20):
        if mount_source(target) is None:return
        p=subprocess.run(['umount',target],capture_output=True,text=True,timeout=30)
        if p.returncode==0:return
        if 'busy' not in p.stderr.lower():raise RuntimeError('Unmount failed for '+target+'; non-busy error')
        time.sleep(3)
    raise RuntimeError('Unmount remained busy for '+target)
def read_json(*args):return json.loads(run(*args))
def save(d):
    d['observed_at']=time.time();p=B/'client.tmp';p.write_text(json.dumps(d,indent=2));p.replace(B/'client-checkpoint.json')
def mount_source(target):
    p=subprocess.run(['findmnt','-rn','-M',target,'-t','nfs,nfs4,cifs','-o','SOURCE'],capture_output=True,text=True)
    values=p.stdout.strip().splitlines() if p.returncode==0 else []
    assert len(values)<=1,'Ambiguous network mount'
    return values[0] if values else None

def update_exports(d,use_new):
    rows=[]
    for item in d['storage']:
        assert mount_source(item['path']) is None,'NFS mount must be disconnected before export update'
        row=dict(item);row['expected']=item['old_export'] if use_new else item['new_export'];row['desired']=item['new_export'] if use_new else item['old_export'];rows.append(row)
    perl=r"""use strict; use warnings; use JSON::PP; use PVE::Storage;
my $v=decode_json(do { local $/; <STDIN> });
PVE::Storage::lock_storage_config(sub {
 my $cfg=PVE::Storage::config();
 for my $r (@{$v}) {
  my $s=PVE::Storage::storage_config($cfg,$r->{id});
  die "Storage type or server mismatch" unless $s->{type} eq 'nfs' && $s->{server} eq $r->{server};
  die "Storage must be disabled" unless $s->{disable};
  die "Export mismatch" unless $s->{export} eq $r->{expected} || $s->{export} eq $r->{desired};
 }
 for my $r (@{$v}) { $cfg->{ids}->{$r->{id}}->{export}=$r->{desired}; }
 PVE::Storage::write_config($cfg);
});
print "OK";
"""
    p=subprocess.run(['perl','-e',perl],input=json.dumps(rows),capture_output=True,text=True,timeout=60)
    assert p.returncode==0 and p.stdout=='OK','Locked storage configuration update failed'

def main(v):
    role=v['role'];action=v['action'];checkpoint=B/'client-checkpoint.json'
    if action=='prepare':
        assert not checkpoint.exists(),'Existing checkpoint requires review'
        B.mkdir(parents=True,exist_ok=True,mode=0o700)
        d={'role':role,'state':'PREPARED','created_at':time.time()}
        (B/'fstab.before').write_bytes(pathlib.Path('/etc/fstab').read_bytes())
        if role=='forge':
            assert read_json('pvesh','get','/nodes/forge-01/tasks','--source','active','--output-format','json')==[]
            (B/'storage.cfg.before').write_bytes(pathlib.Path('/etc/pve/storage.cfg').read_bytes())
            d['storage']=[]
            for name in ['ISO','VM','BACKUP']:
                s=read_json('pvesh','get','/storage/'+name,'--output-format','json')
                assert s['type']=='nfs' and s['export'].startswith('/mnt/Datastore00/')
                d['storage'].append({'id':name,'old_export':s['export'],'new_export':s['export'].replace('/mnt/Datastore00/','/mnt/Datastore00/encrypted/',1),'server':s['server'],'disable':s.get('disable',0),'path':s.get('path','/mnt/pve/'+name)})
            guests=read_json('pvesh','get','/cluster/resources','--type','vm','--output-format','json')
            d['running_media']=[x['vmid'] for x in guests if x['vmid'] in [529,531,532] and x.get('status')=='running']
            for guest in guests:
                if guest.get('status')!='running' or guest.get('type')!='qemu':continue
                c=run('qm','config',str(guest['vmid']))
                assert not any(line.split(':',1)[-1].strip().startswith(('VM:','ISO:','BACKUP:')) for line in c.splitlines() if line.startswith(('scsi','sata','ide','virtio','efidisk','tpmstate')) and not line.startswith('virtiofs')),'Running guest has NAS disk'
                if 'virtiofs' in c:assert guest['vmid'] in [529,531,532],'Unexpected shared-filesystem guest'
            d['cifs']=[]
            for name in ['daemon-plex-media','daemon-media-import','daemon-media-download-ro','daemon-media-download-rw']:
                target='/mnt/'+name;source=mount_source(target);assert source and source.startswith('//')
                d['cifs'].append({'target':target,'source':source})
        elif role=='log':
            d['old_source']=mount_source('/archive');assert d['old_source'] and ':/mnt/Datastore00/daemon-logs' in d['old_source']
            d['new_source']=d['old_source'].replace(':/mnt/Datastore00/',':/mnt/Datastore00/encrypted/',1)
            assert run('systemctl','show','daemon-log-sync.service','-p','ActiveState','--value')=='inactive'
            d['automount_active']=run('systemctl','show','archive.automount','-p','ActiveState','--value')=='active'
            d['timer_active']=run('systemctl','show','daemon-log-sync.timer','-p','ActiveState','--value')=='active'
            script=pathlib.Path('/usr/local/sbin/daemon-log-sync');d['script']=str(script)
            assert script.read_text().count(d['old_source'])==1
            (B/'log-sync.before').write_bytes(script.read_bytes())
        else:raise ValueError('Unknown role')
        save(d)
    else:
        d=json.loads(checkpoint.read_text());assert d['role']==role
        if action=='verify_paused':
            assert d['state']=='PAUSED'
            if role=='forge':
                assert all(run('qm','status',str(vm))=='status: stopped' for vm in d['running_media'])
                assert all(mount_source(x['target']) is None for x in d['cifs'])
                assert all(mount_source(x['path']) is None and read_json('pvesh','get','/storage/'+x['id'],'--output-format','json').get('disable') for x in d['storage'])
            else:
                assert mount_source('/archive') is None
                assert run('systemctl','show','daemon-log-sync.service','-p','ActiveState','--value')=='inactive'
                assert run('systemctl','show','daemon-log-sync.timer','-p','ActiveState','--value')=='inactive'
            save(d)
        elif action=='pause':
            assert d['state']=='PREPARED' or (role=='log' and d['state']=='PAUSING');d['state']='PAUSING';save(d)
            if role=='forge':
                assert read_json('pvesh','get','/nodes/forge-01/tasks','--source','active','--output-format','json')==[]
                for vm in d['running_media']:
                    run('qm','shutdown',str(vm),'--timeout','180',timeout=200)
                    assert run('qm','status',str(vm))=='status: stopped'
                for s in d['storage']:run('pvesm','set',s['id'],'--disable','1')
                for m in d['cifs']:
                    assert mount_source(m['target'])==m['source'];unmount(m['target'])
                for s in d['storage']:
                    if mount_source(s['path']):unmount(s['path'])
            else:
                run('systemctl','stop','daemon-log-sync.timer')
                for attempt in range(120):
                    state=run('systemctl','show','daemon-log-sync.service','-p','ActiveState','--value')
                    if state=='inactive':break
                    assert state in ['active','activating'],'Archive job needs review'
                    time.sleep(3)
                else:raise RuntimeError('Archive job did not drain within six minutes')
                run('systemctl','stop','archive.automount','archive.mount')
                assert mount_source('/archive') is None
            d['state']='PAUSED';save(d)
        elif action in ['reconnect_encrypted','restore_original']:
            assert d['state'] in ['PAUSED','PAUSING','RECONNECTING','RECONNECTED']
            use_new=action=='reconnect_encrypted';d['state']='RECONNECTING';save(d)
            if role=='forge':
                changes=any(read_json('pvesh','get','/storage/'+s['id'],'--output-format','json')['export']!=(s['new_export'] if use_new else s['old_export']) for s in d['storage'])
                if changes:update_exports(d,use_new)
                for s in d['storage']:
                    export=s['new_export'] if use_new else s['old_export']
                    assert not mount_source(s['path']) or mount_source(s['path'])==s['server']+':'+export
                    current=read_json('pvesh','get','/storage/'+s['id'],'--output-format','json')
                    assert current['export']==export
                    run('pvesm','set',s['id'],'--disable',str(int(bool(s['disable']))))
                for item in d['storage']:
                    if not item['disable']:run('perl','-MPVE::Storage','-e','PVE::Storage::activate_storage(PVE::Storage::config(),$ARGV[0]);',item['id'],timeout=90)
                run('pvesm','status',timeout=90)
                for s in d['storage']:
                    if not s['disable']:assert mount_source(s['path'])==s['server']+':'+(s['new_export'] if use_new else s['old_export'])
                for m in d['cifs']:
                    if not mount_source(m['target']):run('mount',m['target'])
                    assert mount_source(m['target'])==m['source']
            else:
                old=d['old_source'];new=d['new_source'] if use_new else old
                for dest,backup in [('/etc/fstab','fstab.before'),(d['script'],'log-sync.before')]:
                    p=pathlib.Path(dest);s=(B/backup).read_text();assert old in s;p.write_text(s.replace(old,new))
                run('systemctl','daemon-reload')
                if d['automount_active']:run('systemctl','start','archive.automount')
                if not mount_source('/archive'):run('systemctl','start','archive.mount')
                assert mount_source('/archive')==new
            d['state']='RECONNECTED';d['encrypted']=use_new;save(d)
        elif action=='resume':
            assert d['state']=='RECONNECTED'
            if role=='forge':
                for vm in d['running_media']:
                    if run('qm','status',str(vm))=='status: stopped':run('qm','start',str(vm),timeout=120)
                    assert run('qm','status',str(vm))=='status: running'
            elif d['timer_active']:run('systemctl','start','daemon-log-sync.timer')
            d['state']='RESUMED';save(d)
        else:raise ValueError('Unknown action')
    return {'role':role,'state':d['state'],'observed_at':d['observed_at'],'encrypted':d.get('encrypted',False)}
if __name__=='__main__':
    try:print(json.dumps(main(json.load(sys.stdin))))
    except Exception as e:
        print(json.dumps({'state':'STOP_CLIENT_STAGE','error_type':type(e).__name__,'reason':str(e)[:160]}));raise SystemExit(1)
