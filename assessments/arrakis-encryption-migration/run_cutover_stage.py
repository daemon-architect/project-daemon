"""Internal operator transport. Private host mapping remains in established access helper."""
import sys,json
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops')
import tls_logging as t
B=Path(__file__).parent
role,action=sys.argv[1:3]
if role in ['forge','log']:
    source=(B/'cutover_clients.py').read_text()
    code='try:\n exec('+repr(source)+')\nexcept SystemExit:pass\n'
    result=t.host(role,code,{'role':role,'action':action},timeout=700)
else:
    assert role=='arrakis'
    result=t.host(role,'''import subprocess,json,sys
v=json.load(sys.stdin);p=subprocess.run(['python3','/var/lib/daemon/arrakis-local-encryption/cutover_nas.py',v['action']],capture_output=True,text=True,timeout=240)
try:d=json.loads(p.stdout)
except:d={'state':'STOP_CUTOVER','error_type':'InvalidReceipt'}
print(json.dumps(d))
''',{'action':action},timeout=260)
(B/('cutover-'+role+'-'+action+'.json')).write_text(json.dumps(result,indent=2))
print(json.dumps(result))
if str(result.get('state','')).startswith('STOP'):raise SystemExit(1)
