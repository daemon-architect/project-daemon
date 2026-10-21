import pathlib,subprocess,json,time,hashlib,os,re
os.umask(0o077)
ROOT=pathlib.Path('/var/lib/daemon/controller-replacement');ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
VM='543';NAME='DAEMON-CTRL-STAGE';state={'state':'preflight','source_vmid':523,'candidate_vmid':543,'production_changed':False,'started_at':time.time()}
def save():(ROOT/'current.json').write_text(json.dumps(state,indent=2))
def run(a,timeout=60):
 p=subprocess.run(a,capture_output=True,text=True,timeout=timeout)
 if p.returncode:
  (ROOT/'last-command-error.log').write_text(p.stderr+p.stdout)
  raise RuntimeError('Command failed: '+a[0])
 return p.stdout
save()
try:
 assert not pathlib.Path('/etc/pve/qemu-server/543.conf').exists(),'Candidate VM slot occupied'
 assert 'running' in run(['qm','status','523'])
 cap=json.loads(run(['pvesh','get','/nodes/forge-01/storage/local-lvm/status','--output-format','json']));assert cap['avail']>200*1024**3
 b=pathlib.Path('/var/lib/daemon/off-arrakis-recovery/latest').resolve();m=json.loads((b/'manifest.json').read_text());f=next(x for x in m['files'] if x['vmid']==523)['archive'];src=b/f['file'];assert src.stat().st_size==f['bytes'];state['state']='validating_archive';save()
 h=hashlib.sha256()
 with src.open('rb') as inp:
  for block in iter(lambda:inp.read(16*1024**2),b''):h.update(block)
 assert h.hexdigest()==f['sha256'],'Recovery archive digest mismatch'
 state.update(state='restoring_offline',source_archive=src.name,source_sha256=h.hexdigest());save()
 run(['qmrestore',str(src),VM,'--storage','local-lvm','--unique','1','--start','0','--bwlimit','102400'],1800)
 conf=run(['qm','config',VM]);remove=[l.split(':',1)[0] for l in conf.splitlines() if re.match(r'^(net\d+|hostpci\d+|usb\d+|virtiofs\d+|hookscript|args):',l)]
 if remove:run(['qm','set',VM,'--delete',','.join(remove)])
 run(['qm','set',VM,'--name',NAME,'--onboot','0','--agent','enabled=1','--cores','4','--memory','8192','--balloon','0','--description','Enterprise controller replacement staging. Network disconnected; never run alongside production automation. Pending LVM conversion and acceptance.'])
 conf=run(['qm','config',VM]);assert not re.search(r'^(net\d+|hostpci\d+|usb\d+|virtiofs\d+|hookscript|args):',conf,re.M);assert 'stopped' in run(['qm','status',VM])
 run(['qm','set',VM,'--scsi1','local-lvm:64,discard=on,iothread=1,ssd=1'])
 c=json.loads(run(['pvesh','get','/nodes/forge-01/qemu/'+VM+'/config','--output-format','json']));state.update(state='offline_restore_ready',network_interfaces=0,onboot=False,new_disk_gib=64,source_volume=c['scsi0'].split(',')[0],target_volume=c['scsi1'].split(',')[0],finished_at=time.time());save()
except Exception as e:state.update(state='failed',reason=str(e)[:180]);save();raise
