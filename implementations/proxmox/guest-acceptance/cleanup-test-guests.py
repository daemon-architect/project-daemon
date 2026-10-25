import subprocess,json,pathlib,sys,time,hashlib,shutil
v=json.load(sys.stdin)
def c(*args,timeout=60):
 p=subprocess.run(args,capture_output=True,text=True,timeout=timeout);assert p.returncode==0,'Cleanup command failed: '+args[0];return p.stdout
resources=json.loads(c('pvesh','get','/cluster/resources','--type','vm','--output-format','json'));before={g['vmid']:(g.get('node'),g.get('status')) for g in resources if g['vmid'] not in (590,591)}
for vmid,name in ((591,'CHECK-RESTORE-F02'),(590,'CHECK-FORGE02')):
 cfg=json.loads(c('pvesh','get','/nodes/forge-02/qemu/'+str(vmid)+'/config','--output-format','json'));assert cfg['name']==name and 'temporary' in cfg.get('tags','')
 c('qm','shutdown',str(vmid),'--timeout','60',timeout=75);assert 'stopped' in c('qm','status',str(vmid))
 c('qm','destroy',str(vmid),'--purge','1','--destroy-unreferenced-disks','1',timeout=90)
archive=pathlib.Path(v['backup_file']);assert archive.parent==pathlib.Path('/var/lib/vz/dump') and archive.name.startswith('vzdump-qemu-590-') and archive.name.endswith('.vma.zst');assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==v['backup_sha256'];removed_bytes=archive.stat().st_size;archive.unlink()
for suffix in ('.log','.vma.zst.notes'):
 p=archive.with_name(archive.name.replace('.vma.zst','')+suffix) if suffix=='.log' else pathlib.Path(str(archive)+'.notes')
 if p.exists():p.unlink()
iso=pathlib.Path('/var/lib/vz/template/iso/daemon-forge02-acceptance-seed.iso');removed_bytes+=iso.stat().st_size;iso.unlink()
p=pathlib.Path('/var/lib/vz/import/daemon-acceptance');assert p.is_dir() and not p.is_symlink();removed_bytes+=sum(f.stat().st_size for f in p.rglob('*') if f.is_file());shutil.rmtree(p)
after=json.loads(c('pvesh','get','/cluster/resources','--type','vm','--output-format','json'));assert before=={g['vmid']:(g.get('node'),g.get('status')) for g in after}
print(json.dumps({'temporary_guests_removed':2,'temporary_backups_removed':1,'seed_and_image_copy_removed':True,'file_bytes_reclaimed':removed_bytes,'temporary_vm_disks_removed':True,'production_states_preserved':True,'guest_count':len(after),'forge02_guest_count':sum(g.get('node')=='forge-02' for g in after),'observed_at':time.time()}))
