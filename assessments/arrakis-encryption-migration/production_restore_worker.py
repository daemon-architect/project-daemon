import pathlib,subprocess,json,time,re,base64,os,hashlib
os.umask(0o077)
ROOT=pathlib.Path('/var/lib/daemon/production-recovery-restore-test');ROOT.mkdir(mode=0o700,exist_ok=True)
VM='995';NAME='CTRL-PRODUCTION-RESTORE-ISOLATED'
v=json.loads((ROOT/'input.json').read_text());ARCHIVE=pathlib.Path(v['archive'])

state={'started_at':time.time(),'source_vmid':523,'test_vmid':995,'state':'preflight','production_modified':False};created=False

def save():(ROOT/'current.json').write_text(json.dumps(state,indent=2))
def cmd(a,timeout=30):
 p=subprocess.run(a,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Command failed: '+a[0]+' '+a[1])
 return p.stdout
save()
try:
 assert not pathlib.Path('/etc/pve/qemu-server/'+VM+'.conf').exists(),'Test VM occupied'
 assert ARCHIVE.is_file() and not ARCHIVE.is_symlink()
 state['state']='verifying_archive';save()
 digest=hashlib.sha256()
 with ARCHIVE.open('rb') as f:
  for block in iter(lambda:f.read(8*1024**2),b''):digest.update(block)
 assert digest.hexdigest()==v['sha256'],'Staged archive checksum mismatch'
 state['staged_archive_checksum_matches']=True;save()
 space=json.loads(cmd(['pvesh','get','/nodes/forge-01/storage/local-lvm/status','--output-format','json']));assert space['avail']>200*1024**3
 state['state']='restoring';save()
 cmd(['qmrestore',str(ARCHIVE),VM,'--storage','local-lvm','--unique','1','--start','0','--bwlimit','102400'],1200);created=True
 conf=cmd(['qm','config',VM]);remove=[l.split(':',1)[0] for l in conf.splitlines() if re.match(r'^(net\d+|hostpci\d+|usb\d+|virtiofs\d+|hookscript|args):',l)]
 remove += [l.split(':',1)[0] for l in conf.splitlines() if re.match(r'^(ide|sata|scsi)\d+:',l) and 'media=cdrom' in l]
 if remove:cmd(['qm','set',VM,'--delete',','.join(sorted(set(remove)))])
 cmd(['qm','set',VM,'--name',NAME,'--onboot','0','--agent','enabled=1','--cores','4','--memory','8192','--balloon','0','--description','Disposable isolated recovery test; no network interfaces or host passthrough.'])
 conf=cmd(['qm','config',VM]);assert not re.search(r'^(net\d+|hostpci\d+|usb\d+|virtiofs\d+|hookscript|args):',conf,re.M)
 for line in conf.splitlines():
  if re.match(r'^(scsi\d+|sata\d+|virtio\d+|ide\d+|efidisk\d+|tpmstate\d+):',line):
   value=line.split(': ',1)[1];assert value.startswith(('local-lvm:','none,')),'Unexpected restored device source'
 state.update(state='booting',network_interfaces=0,isolation_verified=True);save();cmd(['qm','start',VM])
 deadline=time.monotonic()+180
 while time.monotonic()<deadline:
  p=subprocess.run(['qm','guest','cmd',VM,'ping'],capture_output=True,timeout=10)
  if p.returncode==0:break
  time.sleep(5)
 else:raise RuntimeError('Isolated guest agent unavailable')
 ciphertext=base64.b64encode(pathlib.Path('/var/lib/daemon/off-arrakis-recovery/caladan-key/pool-key.cms').read_bytes()).decode()
 guest=r'''import pathlib,subprocess,json,base64,re
key=pathlib.Path('/opt/daemon/secrets/infrastructure/arrakis-config-backup/recipient.key')
p=subprocess.run(['openssl','cms','-decrypt','-binary','-inform','DER','-inkey',str(key)],input=base64.b64decode(CIPHERTEXT),capture_output=True,timeout=15)
valid=False
if p.returncode==0:
 try:
  d=json.loads(p.stdout);valid=bool(re.fullmatch('[0-9a-fA-F]{64}',d.get('caladan','')))
 except Exception:pass
checks={'restored_recipient_key_exists':key.is_file(),'current_forge_escrow_decrypts':p.returncode==0,'valid_pool_key_format':valid,'key_material_output':False}
checks['key_permissions_restricted']=key.stat().st_mode & 0o077 == 0
checks['phoenix_api_active']=subprocess.run(['systemctl','is-active','--quiet','phoenix-api.service']).returncode==0
r=pathlib.Path('/opt/daemon/state/phoenix/reminders/items.json');checks['records_readable']=isinstance(json.loads(r.read_text()).get('items'),list)
checks['loopback_only']=all(p.name=='lo' for p in pathlib.Path('/sys/class/net').iterdir())
print(json.dumps(checks))
'''.replace('CIPHERTEXT',repr(ciphertext))
 r=json.loads(cmd(['qm','guest','exec',VM,'--','python3','-c',guest],60))
 if not r.get('exited') and 'pid' in r:
  for _ in range(20):
   time.sleep(2);r=json.loads(cmd(['qm','guest','exec-status',VM,str(r['pid'])]));
   if r.get('exited'):break
 assert r.get('exited') and r.get('exitcode')==0,'Guest key verification failed'
 checks=json.loads(r['out-data']);assert checks['restored_recipient_key_exists'] and checks['current_forge_escrow_decrypts'] and checks['valid_pool_key_format'] and checks['key_permissions_restricted'] and checks['phoenix_api_active'] and checks['records_readable'] and checks['loopback_only']
 state.update(state='verified',checks=checks,verified_at=time.time());save()
except Exception as e:state.update(state='failed',reason=str(e)[:120]);save()
finally:
 if created:
  try:
   conf=cmd(['qm','config',VM]);assert 'name: '+NAME in conf
   if 'running' in cmd(['qm','status',VM]):
    try:cmd(['qm','shutdown',VM,'--timeout','45'],55)
    except Exception:cmd(['qm','stop',VM])
   assert 'stopped' in cmd(['qm','status',VM]);cmd(['qm','destroy',VM,'--purge','1'],180);state['temporary_vm_removed']=True
  except Exception as e:state['cleanup_failed']=True
 state['finished_at']=time.time();save()
