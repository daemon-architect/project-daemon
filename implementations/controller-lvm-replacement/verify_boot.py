import pathlib,subprocess,json,time,re
R=pathlib.Path('/var/lib/daemon/controller-replacement');VM='543'
def run(a,timeout=60):
 p=subprocess.run(a,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Verification command failed: '+a[0])
 return p.stdout
state=json.loads((R/'current.json').read_text())
def save():(R/'current.json').write_text(json.dumps(state,indent=2))
try:
 assert state['state']=='isolated_boot_ready';c=run(['qm','config',VM]);assert 'name: DAEMON-CTRL-STAGE' in c and not re.search(r'^net\d+:',c,re.M);assert 'stopped' in run(['qm','status',VM])
 state['state']='testing_isolated_boot';save();run(['qm','start',VM])
 for _ in range(60):
  if subprocess.run(['qm','guest','cmd',VM,'ping'],capture_output=True,timeout=8).returncode==0:break
  time.sleep(3)
 else:raise RuntimeError('Native guest agent unavailable after isolated boot')
 code=r'''import subprocess,json,pathlib
run=lambda *a:subprocess.check_output(a,text=True).strip()
root=json.loads(run('findmnt','-J','/'))['filesystems'][0];assert root['source']=='/dev/mapper/ctrlvg-root' and root['fstype']=='ext4'
lv=json.loads(run('lvs','--reportformat','json','--units','b','--nosuffix','-o','lv_size','ctrlvg/root'))['report'][0]['lv'][0];assert int(float(lv['lv_size']))==56*1024**3
vg=json.loads(run('vgs','--reportformat','json','--units','b','--nosuffix','-o','vg_free','ctrlvg'))['report'][0]['vg'][0];assert int(float(vg['vg_free']))>6*1024**3
assert not run('ip','route','show','default');assert set(pathlib.Path('/sys/class/net').iterdir())=={pathlib.Path('/sys/class/net/lo')}
masked=json.loads(pathlib.Path('/var/lib/daemon/controller-replacement-staging/masked-units.json').read_text());assert all((pathlib.Path('/etc/systemd/system')/u).is_symlink() and (pathlib.Path('/etc/systemd/system')/u).readlink()==pathlib.Path('/dev/null') for u in masked)
swap=run('swapon','--show=NAME,SIZE','--bytes','--noheadings');assert '/swapfile' in swap
print(json.dumps({'root_lvm_ext4':True,'root_gib':56,'vg_free_gib':round(float(vg['vg_free'])/1024**3,2),'swap_file_active':True,'network_interfaces':0,'automation_masked':len(masked),'efi_boot':pathlib.Path('/sys/firmware/efi').exists(),'kernel':run('uname','-r')}))'''
 result=json.loads(run(['qm','guest','exec',VM,'--timeout','60','--','python3','-c',code],75));assert result.get('exited') and result.get('exitcode')==0,'Guest acceptance failed';checks=json.loads(result['out-data']);assert checks['efi_boot']
 state.update(state='isolated_boot_verified',boot_checks=checks,verified_at=time.time());save()
 run(['qm','shutdown',VM,'--timeout','60'],75);assert 'stopped' in run(['qm','status',VM]);state['candidate_powered_off']=True;save()
except Exception as e:state.update(state='verification_failed',reason=str(e)[:180]);save();raise
