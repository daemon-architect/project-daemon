import pathlib,json,os,time,uuid,subprocess
assert subprocess.run(['systemctl','is-active','--quiet','auditd']).returncode==0
p=pathlib.Path('/etc/systemd/network')/('.daemon-audit-check-'+uuid.uuid4().hex);assert not p.exists();start=time.time()
try:
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
finally:p.unlink(missing_ok=True)
log=pathlib.Path('/var/log/audit/audit.log');found=False
for _ in range(10):
 with log.open('rb') as f:f.seek(max(0,log.stat().st_size-2*1024*1024));data=f.read()
 if p.name.encode() in data:found=True;break
 time.sleep(.5)
print(json.dumps({'probe':p.name,'pid':os.getpid(),'started_at':start,'local_audit_event':found,'probe_removed':not p.exists(),'hostname':subprocess.check_output(['hostname','-s'],text=True).strip()}))
