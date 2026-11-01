"""Root-only serial inspection of an exactly owned isolated copy. No transcript export."""
import base64,json,os,pathlib,pty,re,select,signal,stat,time,subprocess

def protected_password(profile):
 ref=profile.get('serial_credentials',{});p=pathlib.Path(ref['file']);st=p.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077 or st.st_size>65536:raise ValueError('Serial credential reference is not root-only')
 value=json.loads(p.read_text());keys=ref.get('path')
 if not isinstance(keys,list) or not keys or not all(isinstance(k,str) and re.fullmatch('[A-Za-z0-9_]+',k) for k in keys):raise ValueError('Invalid serial credential reference')
 for key in keys:value=value[key]
 if not isinstance(value,str) or not 1<=len(value)<=512 or any(c in value for c in '\r\n\x00'):raise ValueError('Invalid protected serial credential')
 return value

def inspect(profile,vmid,run_id,source,timeout=60,node="forge-01"):
 if vmid!=9910 or not re.fullmatch('[0-9a-f]{32}',run_id):raise ValueError('Unowned serial inspection target')
 if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9.-]{0,62}',node):raise ValueError('Invalid isolated node')
 config=json.loads(subprocess.check_output(['pvesh','get','/nodes/'+node+'/qemu/'+str(vmid)+'/config','--output-format','json'],text=True,stderr=subprocess.PIPE,timeout=15))
 if config.get('description')!='enterprise-restore-assurance:'+run_id or config.get('name')!='VERIFY-'+profile['id'].upper() or any(re.fullmatch('net[0-9]+',k) for k in config) or int(config.get('onboot',0))!=0:raise ValueError('Owned serial inspection isolation changed')
 compile(source,'isolated-restore-probe','exec');password=protected_password(profile);pid,fd=pty.fork()
 if pid==0:os.execl('/usr/sbin/qm','qm','terminal',str(vmid))
 buffer='';echo_off=False
 def wait(pattern,seconds=20):
  nonlocal buffer
  deadline=time.monotonic()+seconds
  while time.monotonic()<deadline:
   if re.search(pattern,buffer):value=buffer;buffer='';return value
   if select.select([fd],[],[],0.3)[0]:
    try:buffer+=os.read(fd,65536).decode(errors='replace')
    except OSError:raise RuntimeError('Owned serial connection closed')
  raise TimeoutError('Owned serial prompt deadline exceeded')
 def send(value):os.write(fd,value.encode())
 prompt=r'\]\#\s*$|root@[^\r\n]*#\s*$'
 try:
  wait(r'Ctrl\+O[^\r\n]*',8);time.sleep(0.4);send('\r');value=wait(r'login:\s*$|'+prompt)
  if re.search(r'login:\s*$',value):send('root\r');wait(r'Password:\s*$');send(password+'\r');wait(prompt)
  del password
  send('export HISTFILE=/dev/null; stty -echo\r');wait(prompt);echo_off=True
  path='/root/.daemon-restore-probe-'+run_id;token='DAEMON_RESTORE_INPUT_END';encoded=base64.b64encode(source.encode()).decode();send("umask 077; cat > "+path+" <<'"+token+"'\r")
  for i in range(0,len(encoded),300):send(encoded[i:i+300]+'\r')
  send(token+'\r');wait(prompt)
  command="python3 -c 'import base64,pathlib;p=pathlib.Path(\""+path+"\");s=base64.b64decode(p.read_bytes());p.unlink();exec(compile(s,\"isolated-restore-probe\",\"exec\"))'\r";send(command);text=wait(prompt,timeout);values=[line.strip() for line in text.splitlines() if line.strip().startswith('{') and line.strip().endswith('}')]
  if not values:raise ValueError('Structured isolated serial result unavailable')
  value=json.loads(values[-1]);send('stty echo; logout\r');echo_off=False;return value
 finally:
  try:
   if echo_off:send('\x03\rstty echo; logout\r')
   send('\x0f')
  except OSError:pass
  try:os.kill(pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:os.waitpid(pid,0)
  except ChildProcessError:pass
  os.close(fd)
