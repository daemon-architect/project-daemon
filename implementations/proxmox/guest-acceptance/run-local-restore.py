import subprocess,json,pathlib,time,uuid,hashlib

def c(*args,timeout=60):
 p=subprocess.run(args,capture_output=True,text=True,timeout=timeout);assert p.returncode==0,'Acceptance command failed: '+args[0];return p.stdout

def guest(vmid,code):
 r=json.loads(c('qm','guest','exec',str(vmid),'--','python3','-c',code,timeout=60));assert r.get('exitcode')==0,'Guest check failed';return json.loads(r['out-data'])
resources=json.loads(c('pvesh','get','/cluster/resources','--type','vm','--output-format','json'));assert not any(g.get('vmid')==591 for g in resources)
before={g['vmid']:(g.get('node'),g.get('status')) for g in resources if g['vmid']!=590}
cfg=json.loads(c('pvesh','get','/nodes/forge-02/qemu/590/config','--output-format','json'));assert cfg['name']=='CHECK-FORGE02' and 'temporary' in cfg.get('tags','')
marker=uuid.uuid4().hex
created=guest(590,"import pathlib,os,json;p=pathlib.Path('/var/lib/daemon-acceptance');p.mkdir(exist_ok=True);f=(p/'restore-marker').open('w');f.write("+repr(marker)+");f.flush();os.fsync(f.fileno());f.close();print(json.dumps({'marker_created':True}))")
p=pathlib.Path('/var/lib/vz/dump');old=set(p.glob('vzdump-qemu-590-*.vma.zst'))
c('vzdump','590','--storage','local','--mode','snapshot','--compress','zstd','--remove','0',timeout=300)
files=set(p.glob('vzdump-qemu-590-*.vma.zst'))-old;assert len(files)==1;archive=files.pop();archive.chmod(0o600)
c('qmrestore',str(archive),'591','--storage','local-lvm','--unique','1',timeout=300)
c('qm','set','591','--name','CHECK-RESTORE-F02','--onboot','0','--delete','net0,ide2','--tags','acceptance;temporary;isolated-restore')
restored=json.loads(c('pvesh','get','/nodes/forge-02/qemu/591/config','--output-format','json'));assert not any(k.startswith('net') and k[3:].isdigit() for k in restored)
c('qm','start','591')
ready=False
for _ in range(18):
 probe=subprocess.run(['qm','agent','591','ping'],capture_output=True,text=True,timeout=10)
 if probe.returncode==0:ready=True;break
 time.sleep(3)
assert ready,'Restored guest agent unavailable'
result=guest(591,"import pathlib,json,socket;print(json.dumps({'marker_matches':pathlib.Path('/var/lib/daemon-acceptance/restore-marker').read_text()=="+repr(marker)+",'hostname':socket.gethostname()}))")
assert result['marker_matches']
after=json.loads(c('pvesh','get','/cluster/resources','--type','vm','--output-format','json'));assert before=={g['vmid']:(g.get('node'),g.get('status')) for g in after if g['vmid'] not in (590,591)},'Production guest state changed'
print(json.dumps({'backup_created':True,'backup_bytes':archive.stat().st_size,'backup_sha256':hashlib.file_digest(archive.open('rb'),'sha256').hexdigest(),'restored_guest_booted':True,'restored_agent_active':True,'marker_matches':True,'restore_network_disconnected':True,'production_states_preserved':True,'backup_scope':'Forge-02 local storage only; not independent off-host recovery','backup_file':str(archive),'observed_at':time.time()}))
