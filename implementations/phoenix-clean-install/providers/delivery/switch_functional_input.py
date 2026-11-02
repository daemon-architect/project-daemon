#!/usr/bin/python3
"""Reconcile only the functional monitor's delivery input with the canonical file."""
import argparse,copy,hashlib,json,os,pathlib,shutil,time
import delivery_assurance as d
import install as kit
CONFIG=pathlib.Path('/etc/daemon/functional-assurance.json')
OLD='/opt/daemon/state/phoenix/coverage-remediation-current.json'
NEW='/var/lib/phoenix-delivery/current.json'
def plan(value):
 if not isinstance(value,dict) or not isinstance(value.get('receipts'),dict) or value['receipts'].get('delivery') not in [OLD,NEW]:raise ValueError('Unexpected functional delivery input')
 result=copy.deepcopy(value);result['receipts']['delivery']=NEW;return result,result!=value

def apply(expected):
 if os.geteuid()!=0:raise PermissionError('Root required')
 p=d.protected(CONFIG,65536,True);raw=p.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Concurrent functional configuration change')
 before=d.strict_loads(raw);after,changed=plan(before)
 if not changed:return {'changed':False}
 current=d.strict_loads(d.protected(NEW,1048576).read_text());now=time.time()
 if current.get('available') is not True or not d.fresh(current.get('observed_at'),now,1200) or {x['name'] for x in current.get('hosts',[])}!=set(before['delivery_hosts']):raise ValueError('Current canonical receipt/cohort required')
 cp=pathlib.Path('/var/backups/daemon')/('functional-delivery-input-'+str(time.time_ns())+'.json');shutil.copy2(p,cp);cp.chmod(0o600);st=p.stat();body=(json.dumps(after,indent=2)+'\n').encode()
 if p.read_bytes()!=raw:raise ValueError('Concurrent functional configuration change')
 kit.put(p,body,st.st_mode&0o777,st.st_uid,st.st_gid);return {'changed':True,'checkpoint':cp.name,'configuration_sha256':hashlib.sha256(body).hexdigest(),'other_fields_preserved':True,'service_action':False}

def main():
 p=argparse.ArgumentParser();p.add_argument('--expected-current-sha256',required=True);a=p.parse_args();print(json.dumps(apply(a.expected_current_sha256)))
if __name__=='__main__':main()
