#!/usr/bin/python3
"""Reconnect native dependency selection to the visible evidence dialog; R69.4."""
import pathlib,hashlib,json,os,time,tempfile
b=pathlib.Path('/opt/daemon/phoenix-next/web');env=b/'environment.js';cmd=b/'command.js';old=env.read_text();prior=cmd.read_text();assert hashlib.sha256(old.encode()).hexdigest()=='8806a03e7dd2673402d2fb25c918f3af9441d85e6d62f51903e822715ebc001b';assert hashlib.sha256(prior.encode()).hexdigest()=='2991b9bb6df550d320b3a232a4b1917d8709d3769dffa5fa34880f95b01cd263'
needle="if(n){selected=n.dataset.modelNode;redraw?.();return}"
replacement="if(n){selected=n.dataset.modelNode;redraw?.();const dialog=document.getElementById('controls-evidence-dialog'),panel=document.getElementById('controls-evidence-content');if(dialog&&panel&&current?.nodes){panel.innerHTML=selectedPanel(current.nodes,current.edges||[]);if(!dialog.open)dialog.showModal();}return}"
assert old.count(needle)==1;new=old.replace(needle,replacement,1)
a="esc(state(n)==='unknown'?'Current evidence is unavailable.':n.detail)";z="esc(state(n)==='unknown'?'Verification is unavailable. Last recorded finding: '+(n.detail||'No finding recorded.'):n.detail)";assert new.count(a)==1;new=new.replace(a,z,1)
anchor=" const tab=e.target.closest('[data-controls-tab]');";assert new.count(anchor)==1;new=new.replace(anchor," if(e.target?.id==='controls-evidence-dialog'){e.target.close();return;}\n"+anchor,1)
assert prior.count("const PHOENIX_UI_VERSION='R69.3';")==1;version=prior.replace("const PHOENIX_UI_VERSION='R69.3';","const PHOENIX_UI_VERSION='R69.4';",1)
cp=pathlib.Path('/var/backups/daemon')/('phoenix-node-dialog-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
for p,s in [(env,new),(cmd,version)]:
 (cp/p.name).write_bytes(p.read_bytes());(cp/p.name).chmod(0o600);st=p.stat();fd,n=tempfile.mkstemp(prefix='.'+p.name+'.',dir=p.parent)
 try:
  with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),st.st_mode&0o777);os.fchown(f.fileno(),st.st_uid,st.st_gid);f.write(s);f.flush();os.fsync(f.fileno())
  os.replace(n,p)
 finally:
  if os.path.exists(n):os.unlink(n)
print(json.dumps({'deployed':True,'checkpoint':str(cp),'version':'R69.4','environment_sha256':hashlib.sha256(env.read_bytes()).hexdigest(),'command_sha256':hashlib.sha256(cmd.read_bytes()).hexdigest(),'api_service_restarted':False}))
