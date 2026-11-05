"""Preserve the forced receiver's existing protocol/redactor; append bounded caches."""
import ast,json,os,pathlib,shutil,time,hashlib
RECEIVER=pathlib.Path('/usr/local/bin/daemon-wazuh-observe')

RUNTIME_GUARD="  _daemon_probe=__import__('subprocess').run(['systemctl','show','daemon-wazuh-anomaly-retention.service','daemon-wazuh-anomaly-retention.timer','-p','Id','-p','Result','-p','ActiveState','-p','UnitFileState'],capture_output=True,text=True,timeout=2)\n  if _daemon_probe.returncode:raise ValueError('Retention unit observation failed')\n  _daemon_units={}\n  for _daemon_block in _daemon_probe.stdout.strip().split('\\n\\n'):\n   _daemon_unit=dict(line.split('=',1) for line in _daemon_block.splitlines() if '=' in line)\n   _daemon_units[_daemon_unit.get('Id','')]=_daemon_unit\n  _daemon_retention_service=_daemon_units.get('daemon-wazuh-anomaly-retention.service',{})\n  _daemon_retention_timer=_daemon_units.get('daemon-wazuh-anomaly-retention.timer',{})\n  _daemon_retention['last_attempt_result']=_daemon_retention_service.get('Result','unverified')\n  _daemon_retention['schedule_enabled']=_daemon_retention_timer.get('UnitFileState')=='enabled' and _daemon_retention_timer.get('ActiveState')=='active'\n  if not _daemon_retention['schedule_enabled'] or _daemon_retention['last_attempt_result']!='success':\n   _daemon_retention['available']=False\n   _daemon_retention['error']='Retention schedule is disabled, unavailable or its last execution failed'\n"

def integrate():
 old=RECEIVER.read_text();assert 'daemon-wazuh-anomaly/current.json' not in old,'Already integrated; inspect before reapplying'
 tree=ast.parse(old);last=tree.body[-1];assert isinstance(last,ast.Expr) and isinstance(last.value,ast.Call) and ast.unparse(last.value.func)=='print';dump=last.value.args[0];assert ast.unparse(dump.func)=='json.dumps';original=ast.unparse(dump.args[0]);assert any(isinstance(n,ast.FunctionDef) and n.name=='red' for n in tree.body),'Existing redactor required'
 addon="_daemon_anomaly_response = "+original+'''\ntry:
 _daemon_anomaly_path=__import__('pathlib').Path('/var/lib/daemon-wazuh-anomaly/current.json')
 if _daemon_anomaly_path.stat().st_size>262144:raise ValueError('Anomaly cache exceeds bound')
 _daemon_anomaly_cache=json.loads(_daemon_anomaly_path.read_text())
 if not -5<=__import__('time').time()-float(_daemon_anomaly_cache.get('observed_at',0))<=180:_daemon_anomaly_cache['available']=False
 try:
  _daemon_retention_path=__import__('pathlib').Path('/var/lib/daemon-wazuh-anomaly-retention/current.json')
  if _daemon_retention_path.stat().st_size>16384:raise ValueError('Retention cache exceeds bound')
  _daemon_retention=json.loads(_daemon_retention_path.read_text())
  if not -5<=__import__('time').time()-float(_daemon_retention.get('observed_at',0))<=172800:_daemon_retention['available']=False
  _daemon_anomaly_cache['retention']=_daemon_retention
 except Exception:_daemon_anomaly_cache['retention']={'available':False}
 _daemon_anomaly_response['anomaly_detection']=red(_daemon_anomaly_cache)
except Exception:_daemon_anomaly_response['anomaly_detection']={'available':False,'detectors':[],'error':'Native anomaly observation unavailable'}
print(json.dumps(_daemon_anomaly_response))
'''
 addon=addon.replace("  _daemon_anomaly_cache['retention']=_daemon_retention",RUNTIME_GUARD+"  _daemon_anomaly_cache['retention']=_daemon_retention")
 new=''.join(old.splitlines(keepends=True)[:last.lineno-1])+addon;compile(new,str(RECEIVER),'exec')
 cp=pathlib.Path('/var/backups/daemon')/('wazuh-anomaly-receiver-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(RECEIVER,cp/'receiver.before');st=RECEIVER.stat();tmp=RECEIVER.with_suffix('.pending');tmp.write_text(new);tmp.chmod(st.st_mode&0o777);os.chown(tmp,st.st_uid,st.st_gid);tmp.replace(RECEIVER)
 return {'checkpoint':str(cp),'installed_sha256':hashlib.sha256(RECEIVER.read_bytes()).hexdigest()}
if __name__=='__main__':print(json.dumps(integrate()))
