"""Pinned management SSH adapters; configuration supplies paths, never key contents."""
import json,shlex,subprocess,types
class Transport:
 def __init__(self,configuration):self.configuration=configuration
 def _profile(self,name):return self.configuration()['connections'][name]
 def _ssh(self,name,command,stdin='',timeout=60):
  p=self._profile(name);args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=8','-i',p['identity_file']]
  if p.get('known_hosts'):args+=['-o','UserKnownHostsFile='+p['known_hosts']]
  if p.get('host_key_alias'):args+=['-o','HostKeyAlias='+p['host_key_alias']]
  args += [p['user']+'@'+p['address'],command]
  r=subprocess.run(args,input=stdin,capture_output=True,text=True,timeout=timeout)
  if r.returncode:raise RuntimeError('management_transport_failed:'+name)
  if len(r.stdout)>1024*1024:raise RuntimeError('management_response_too_large')
  return r.stdout
 def host(self,name,code,data=None,timeout=60):
  if name=='forge':return json.loads(self._ssh(name,'python3 -c '+shlex.quote(code),json.dumps(data or {}),timeout))
  if name=='ctrl':
   cfg=self.configuration();profile=cfg['connections']['ctrl'];payload={'code':code,'data':data or {},'timeout':timeout-10,'address':profile['address'],'identity_file':profile['forge_identity_file'],'vmid':profile['vmid']}
   wrapper=r'''import json,subprocess,sys,shlex
v=json.load(sys.stdin);args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=8','-i',v['identity_file'],'root@'+v['address'],'python3 -c '+shlex.quote(v['code'])];r=subprocess.run(args,input=json.dumps(v['data']),capture_output=True,text=True,timeout=max(15,v['timeout']))
if r.returncode==255:
 q=subprocess.run(['qm','guest','exec',str(v['vmid']),'--timeout',str(max(10,min(90,v['timeout']))),'--pass-stdin','1','--','python3','-c',v['code']],input=json.dumps(v['data']),capture_output=True,text=True,timeout=max(20,v['timeout']+10));assert q.returncode==0,'controller_management_unavailable';d=json.loads(q.stdout);assert d.get('exitcode')==0 and d.get('exited') and not d.get('out-truncated'),'controller_probe_failed';print(d['out-data'])
else:
 assert r.returncode==0,'controller_probe_failed';print(r.stdout)
'''
   return self.host('forge',wrapper,payload,timeout+20)
  if name=='arrakis':
   profile=self._profile(name);payload={'code':code,'data':data or {},'address':profile['address'],'timeout':timeout-10}
   wrapper=r'''import json,subprocess,sys,shlex
v=json.load(sys.stdin);args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','root@'+v['address'],'python3 -c '+shlex.quote(v['code'])];r=subprocess.run(args,input=json.dumps(v['data']),capture_output=True,text=True,timeout=max(15,v['timeout']));assert r.returncode==0,'nas_management_failed';print(r.stdout)'''
   return self.host('ctrl',wrapper,payload,timeout+20)
  if name=='caladan':return json.loads(self._ssh(name,'python3 -c '+shlex.quote(code),json.dumps(data or {}),timeout))
  raise ValueError('unsupported_management_target')
 def cerberus(self,code):return json.loads(self._ssh('cerberus','php',code,65))
class Switch:
 def __init__(self,transport):self.transport=transport
 def call(self,command):return self.transport._ssh('relayx',command,timeout=40).strip()
 def rows(self,path):
  rows=json.loads(self.call(':put [:serialize to=json ['+path+' print as-value]]'));return rows if isinstance(rows,list) else [rows]
class NativeNAS:
 def __init__(self,transport):
  self.transport=transport
  self.a=types.SimpleNamespace(PRE="import json,subprocess\ndef call(name,*args):\n p=subprocess.run(['midclt','call',name]+[json.dumps(a) for a in args],capture_output=True,text=True,timeout=45)\n if p.returncode:raise RuntimeError('native_middleware_call_failed')\n try:return json.loads(p.stdout)\n except ValueError:return {'True':True,'False':False,'None':None}.get(p.stdout.strip(),p.stdout.strip())\n")
 def nas(self,name,code,timeout=60):return self.transport.host(name,code,timeout=timeout)
