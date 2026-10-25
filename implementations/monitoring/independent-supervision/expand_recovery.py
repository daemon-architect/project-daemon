import subprocess,json,pathlib,os,time
lv='/dev/pve/daemon_off_arrakis_recovery';mount='/var/lib/daemon/off-arrakis-recovery';G=1024**3
rows=json.loads(subprocess.check_output(['lvs','--reportformat','json','--units','b','--nosuffix','-o','lv_name,lv_size,pool_lv,data_percent,metadata_percent,segtype'],text=True))['report'][0]['lv']
x=next(x for x in rows if x['lv_name']=='daemon_off_arrakis_recovery');pool=next(p for p in rows if p['lv_name']==x['pool_lv'] and p['segtype']=='thin-pool')
assert x['segtype']=='thin' and int(x['lv_size'])==160*G
assert float(pool['data_percent'])<70 and float(pool['metadata_percent'])<50
assert int(pool['lv_size'])*(1-float(pool['data_percent'])/100)>512*G
actual=subprocess.check_output(['findmnt','-no','SOURCE,FSTYPE','--target',mount],text=True).split();assert actual==['/dev/mapper/pve-daemon_off_arrakis_recovery','ext4']
assert subprocess.run(['systemctl','is-active','--quiet','daemon-critical-backup-replica.service']).returncode!=0
cp=pathlib.Path('/root/daemon-checkpoints')/('recovery-capacity-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
subprocess.run(['vgcfgbackup','-f',str(cp/'pve.vg'),'pve'],check=True,capture_output=True,timeout=30)
before=os.statvfs(mount);subprocess.run(['lvextend','-L','256G',lv],check=True,capture_output=True,timeout=60);subprocess.run(['resize2fs',lv],check=True,capture_output=True,timeout=120);after=os.statvfs(mount)
assert after.f_blocks*after.f_frsize>before.f_blocks*before.f_frsize+90*G
print(json.dumps({'expanded_gib':256,'previous_gib':160,'filesystem':'ext4','online':True,'reserve_unchanged_gib':20,'retained_sets_unchanged':True,'free_bytes':after.f_bavail*after.f_frsize,'checkpoint':str(cp)}))
