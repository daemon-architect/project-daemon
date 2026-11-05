"""Temporary IPv4-options defense for vendor-held TrueNAS CVE-2026-98432.

Not a kernel patch or a complete-remediation assertion. Uses one owned nft
namespace and one supported POSTINIT hook, with independent-access acceptance
before its rollback deadline can be cancelled. No policy flush or OS update.
"""
import hashlib,json,os,pathlib,shlex,socket,subprocess,time
TABLE='daemon_cve_2026_98432'
COMMENT='DAEMON IPv4 TCP critical mitigation'
RULE=chr(10).join(['table inet '+TABLE+' {',' chain input {','  type filter hook input priority -310; policy accept;','  ip protocol tcp ip hdrlength > 5 counter drop',' }','}',''])
BOOT='/usr/sbin/nft list table inet '+TABLE+' >/dev/null 2>&1 || printf %b '+shlex.quote(RULE.replace(chr(10),chr(92)+'n'))+' | /usr/sbin/nft -f -'
BASE=pathlib.Path('/root/daemon-critical-mitigation')
STAGE='initial'
CONTROL=globals().get('REQUEST',{}).get('control_address','127.0.0.1')
def run(a,stdin=None,timeout=25):return subprocess.run(a,input=stdin,capture_output=True,text=True,timeout=timeout)
def call(name,*args):
 p=run(['midclt','call',name]+[json.dumps(x) for x in args],timeout=40)
 if p.returncode:raise RuntimeError('Native middleware action failed')
 try:return json.loads(p.stdout)
 except ValueError:return {'True':True,'False':False,'None':None}.get(p.stdout.strip(),p.stdout.strip())
def nft():
 p=run(['/usr/sbin/nft','-j','list','ruleset']);assert p.returncode==0;return json.loads(p.stdout)
def own_exists(d):return any((x.get('table') or {}).get('name')==TABLE and x['table'].get('family')=='inet' for x in d['nftables'])
def other_digest(d):
 rows=[x for x in d['nftables'] if 'metainfo' not in x and all(not isinstance(v,dict) or not (v.get('name')==TABLE or v.get('table')==TABLE) for v in x.values())]
 return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
def counter():
 p=run(['/usr/sbin/nft','-j','list','table','inet',TABLE]);assert p.returncode==0;d=json.loads(p.stdout)
 return sum(e['counter']['packets'] for x in d['nftables'] for e in (x.get('rule') or {}).get('expr',[]) if 'counter' in e)
def normal_ssh():
 with socket.create_connection((CONTROL,22),timeout=3):return True
def state(cp):
 assert cp.parent==BASE and cp.is_dir() and not cp.is_symlink() and cp.stat().st_uid==0
 return json.loads((cp/'state.json').read_text())
def put(cp,v):
 p=cp/'state.tmp';p.write_text(json.dumps(v,indent=2));p.chmod(0o600);p.replace(cp/'state.json')
def rollback(cp):
 v=state(cp)
 hooks=call('initshutdownscript.query',[['comment','=',COMMENT]])
 for hook in hooks:
  if hook.get('command')==BOOT:assert call('initshutdownscript.delete',hook['id']) is True
 p=run(['/usr/sbin/nft','delete','table','inet',TABLE]);assert p.returncode==0 or not own_exists(nft())
 v.update(state='rolled_back',rollback_at=time.time());put(cp,v);return {'available':True,'state':'rolled_back'}
def prepare():
 global STAGE
 STAGE='version-and-platform'
 assert os.geteuid()==0 and os.uname().release=='6.12.105-production+truenas'
 assert call('system.version')=='TrueNAS-25.10.7'
 assert run(['sysctl','-n','net.ipv4.tcp_migrate_req']).stdout.strip()=='0'
 STAGE='normal-ssh-control'
 local=json.loads(run(['ip','-j','addr']).stdout)
 assigned={a['local'] for i in local for a in i.get('addr_info',[]) if a.get('family')=='inet'}
 assert CONTROL in assigned,'Control probe must target an address assigned to this NAS'
 assert normal_ssh()
 STAGE='existing-state-and-rule-check'
 before=nft();assert not own_exists(before),'Owned namespace already exists; inspect before changing it'
 assert not call('initshutdownscript.query',[['comment','=',COMMENT]]),'Existing mitigation hook needs review'
 p=run(['/usr/sbin/nft','--check','-f','-'],RULE);assert p.returncode==0,'Rule syntax refused'
 STAGE='isolated-startup-command-test'
 child='('+BOOT+') && ('+BOOT+') && /usr/sbin/nft list table inet '+TABLE+' >/dev/null'
 p=run(['/usr/bin/unshare','--net','/bin/sh','-c',child]);assert p.returncode==0,'Isolated startup-command test failed'
 STAGE='checkpoint-and-rollback'
 BASE.mkdir(mode=0o700,exist_ok=True);BASE.chmod(0o700);cp=BASE/str(time.time_ns());cp.mkdir(mode=0o700)
 unit='daemon-critical-mitigation-rollback-'+cp.name
 v={'state':'prepared','observed_at':time.time(),'checkpoint':str(cp),'rollback_unit':unit,'other_rules_sha256':other_digest(before),'hook_id':None,'rollback_deadline':time.time()+180,'kernel':os.uname().release,'not_a_patch':True};put(cp,v)
 # The rollback source is local, root-owned, and contains only this owned change.
 import inspect
 source=pathlib.Path(__file__).read_text() if '__file__' in globals() and pathlib.Path(__file__).is_file() else REQUEST['source']
 script=cp/'rollback.py';script.write_text('REQUEST='+repr({'action':'rollback','checkpoint':str(cp)})+'\n'+source);script.chmod(0o700)
 p=run(['systemd-run','--quiet','--unit='+unit,'--on-active=180s','--timer-property=AccuracySec=1s','/usr/bin/python3',str(script)]);assert p.returncode==0,'Rollback timer unavailable'
 try:
  STAGE='apply-rule'
  p=run(['/usr/sbin/nft','-f','-'],RULE);assert p.returncode==0
  STAGE='persistent-hook'
  hook=call('initshutdownscript.create',{'type':'COMMAND','command':BOOT,'when':'POSTINIT','enabled':True,'timeout':10,'comment':COMMENT});v['hook_id']=hook['id'];put(cp,v)
  assert normal_ssh() and other_digest(nft())==v['other_rules_sha256']
  STAGE='packet-control-verification'
  count=counter();s=socket.socket(socket.AF_INET,socket.SOCK_STREAM);s.settimeout(1.2)
  try:
   s.setsockopt(socket.IPPROTO_IP,socket.IP_OPTIONS,bytes([1,1,1,1]));s.connect((CONTROL,22));blocked=False
  except socket.timeout:blocked=True
  finally:s.close()
  assert blocked and counter()>count,'Benign options-packet drop not demonstrated'
  assert normal_ssh()
  # Exercise the exact stored, idempotent POSTINIT command without a reboot.
  assert run(['/bin/sh','-c',hook['command']]).returncode==0
  v.update(state='pending_independent_acceptance',observed_at=time.time(),normal_ssh=True,options_probe_blocked=True,drop_counter_increased=True,other_rules_preserved=True,postinit_command_tested=True,postinit_missing_and_existing_table_tested=True,persistent_hook_configured=True,boot_execution_tested=False);put(cp,v);return {'available':True,**v}
 except Exception:
  rollback(cp);raise

def commit(cp):
 v=state(cp);assert v['state']=='pending_independent_acceptance' and time.time()<v['rollback_deadline']
 assert own_exists(nft()) and other_digest(nft())==v['other_rules_sha256'] and normal_ssh()
 hooks=call('initshutdownscript.query',[['id','=',v['hook_id']]])
 assert len(hooks)==1 and hooks[0]['enabled'] and hooks[0]['command']==BOOT and hooks[0]['when']=='POSTINIT'
 p=run(['systemctl','stop',v['rollback_unit']+'.timer']);assert p.returncode==0
 v.update(state='mitigated_vendor_patch_pending',observed_at=time.time(),rollback_cancelled_after_independent_acceptance=True);put(cp,v);return {'available':True,**v}
if __name__=='__main__':
 os.umask(0o077)
 if 'REQUEST' not in globals():REQUEST=json.load(__import__('sys').stdin)
 action=REQUEST['action']
 if action=='prepare':result=prepare()
 elif action=='commit':result=commit(pathlib.Path(REQUEST['checkpoint']))
 elif action=='rollback':result=rollback(pathlib.Path(REQUEST['checkpoint']))
 else:raise ValueError('Unsupported mitigation action')
 print(json.dumps(result))
