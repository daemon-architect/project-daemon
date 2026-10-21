"""Grow only the dedicated recovery LV; preserve two retained and one staging set."""
import pathlib,json,subprocess,os,time

def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=90)
def apply():
 target='/var/lib/daemon/off-arrakis-recovery';device='/dev/pve/daemon_off_arrakis_recovery'
 mount=json.loads(run('findmnt','-J','-T',target,'-o','SOURCE,FSTYPE,TARGET'))['filesystems'][0]
 assert mount['target']==target and mount['fstype']=='ext4' and mount['source']=='/dev/mapper/pve-daemon_off_arrakis_recovery'
 rows=json.loads(run('lvs','--reportformat','json','--units','b','--nosuffix','-o','lv_name,lv_size,pool_lv,data_percent,metadata_percent','pve'))['report'][0]['lv']
 lv=next(x for x in rows if x['lv_name']=='daemon_off_arrakis_recovery');pool=next(x for x in rows if x['lv_name']=='data')
 assert int(float(lv['lv_size']))==128*1024**3 and lv['pool_lv']=='data'
 assert float(pool['data_percent'])<70 and float(pool['metadata_percent'])<70
 assert int(float(pool['lv_size']))*(1-float(pool['data_percent'])/100)>200*1024**3
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('recovery-capacity-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
 run('vgcfgbackup','-f',str(cp/'pve-before.vg'),'pve');(cp/'pve-before.vg').chmod(0o600)
 run('lvextend','-L','160G',device);run('resize2fs',device)
 v=os.statvfs(target);assert v.f_blocks*v.f_frsize>150*1024**3
 return {'recovery_lv_gib':160,'previous_gib':128,'filesystem_bytes':v.f_blocks*v.f_frsize,'free_bytes':v.f_bavail*v.f_frsize,'live_vm_disks_changed':False,'retained_sets_deleted':False,'observed_at':time.time()}
if __name__=='__main__':print(json.dumps(apply()))
