import os,json,time,pathlib,subprocess,secrets
os.umask(0o077)
root=pathlib.Path('/var/tmp/daemon-encryption-benchmark');root.mkdir(mode=0o700,exist_ok=True)
report={'started_at':time.time(),'state':'running','results':[],'method':{'size_bytes':2147483648,'passes':3,'block_size':'1MiB','jobs':1,'ioengine':'psync','direct':True,'primarycache':'metadata','secondarycache':'none','compression':'lz4','end_fsync':True,'scope':'local sequential storage; not network or VM latency'}}
created=[];key=root/'temporary.key';base='Datastore00/daemon-encryption-test-'+str(int(time.time()))
def save():(root/'result.json').write_text(json.dumps(report,indent=2))
def run(a,timeout=30):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=timeout).strip()
def guard():
 assert os.getloadavg()[0]<16,'load limit reached'
 assert run(['zpool','list','-H','-o','health','Datastore00'])=='ONLINE','pool unhealthy'
def properties(ds):return run(['zfs','get','-H','-o','property,value','encryption,compression,recordsize,primarycache,secondarycache,sync',ds])
try:
 guard();report['pool_status_before']=run(['zpool','status','-x','Datastore00']);report['fio_version']=run(['fio','--version'])
 assert 'in progress' not in run(['zpool','status','Datastore00']),'pool maintenance active'
 assert int(run(['zfs','get','-Hp','-o','value','available','Datastore00']))>100*1024**3
 key.write_bytes(secrets.token_bytes(32));key.chmod(0o600)
 for mode in ['plain','encrypted']:
  ds=base+'-'+mode
  args=['zfs','create','-o','quota=4G','-o','compression=lz4','-o','recordsize=128K','-o','primarycache=metadata','-o','secondarycache=none','-o','atime=off','-o','sync=standard','-o','exec=off','-o','setuid=off','-o','devices=off']
  if mode=='encrypted':args+=['-o','encryption=aes-256-gcm','-o','keyformat=raw','-o','keylocation=file://'+str(key)]
  else:args+=['-o','encryption=off']
  run(args+[ds]);created.append(ds);report[mode+'_properties']=properties(ds)
 save()
 for trial in range(3):
  order=['plain','encrypted'] if trial%2==0 else ['encrypted','plain']
  for mode in order:
   ds=base+'-'+mode;mount=run(['zfs','get','-H','-o','value','mountpoint',ds]);path=mount+'/payload.bin'
   for rw in ['write','read']:
    guard();report['current']={'pass':trial+1,'mode':mode,'operation':rw};save()
    args=['nice','-n','10','fio','--name=sequential','--filename='+path,'--rw='+rw,'--bs=1M','--size=2G','--ioengine=psync','--iodepth=1','--numjobs=1','--direct=1','--refill_buffers=1','--randrepeat=1','--buffer_compress_percentage=0','--end_fsync=1','--group_reporting=1','--output-format=json','--eta=never']
    start=time.monotonic();p=subprocess.run(args,capture_output=True,text=True,timeout=120);elapsed=time.monotonic()-start
    assert p.returncode==0,'fio failed with exit '+str(p.returncode)
    d=json.loads(p.stdout)['jobs'][0];assert d['error']==0
    x=d[rw];report['results'].append({'pass':trial+1,'mode':mode,'operation':rw,'bytes':x['io_bytes'],'fio_bytes_per_second':x['bw_bytes'],'wall_seconds_including_flush':elapsed,'wall_mib_s':x['io_bytes']/elapsed/1024**2,'user_cpu_pct':d['usr_cpu'],'system_cpu_pct':d['sys_cpu']});save()
    time.sleep(2)
 report['pool_status_after']=run(['zpool','status','-x','Datastore00']);report['state']='complete'
except Exception as e:report['state']='failed';report['error']=type(e).__name__+': '+str(e)[:100]
finally:
 report['cleanup']={}
 for ds in reversed(created):
  try:run(['zfs','destroy',ds]);report['cleanup'][ds.rsplit('-',1)[-1]]=True
  except Exception:report['cleanup'][ds.rsplit('-',1)[-1]]=False
 key.unlink(missing_ok=True);report['temporary_key_removed']=not key.exists();report['finished_at']=time.time();save()
