"""Expose collector liveness and findings through the existing control exporter."""
import math
import sys
sys.path.insert(0,'/usr/local/lib/daemon')
from monitoring_contracts import NAMES

def metrics(data):
    if not isinstance(data,dict):data={}
    try:
        stamp=float(data.get('observed_at',0))
        if not math.isfinite(stamp) or stamp<0:stamp=0
    except (TypeError,ValueError,OverflowError):stamp=0
    checks=data.get('checks',[])
    if not isinstance(checks,list):checks=[]
    rows={};schema_ok=True
    for row in checks:
        name=row.get('name') if isinstance(row,dict) else None
        if not isinstance(name,str) or name not in NAMES or name in rows:
            schema_ok=False;continue
        if row.get('state') not in ['healthy','attention','expected_offline','findings']:schema_ok=False
        count=row.get('finding_count',0)
        if not isinstance(count,int) or isinstance(count,bool) or not 0<=count<=1000000:schema_ok=False
        if row.get('state')=='findings' and not count:schema_ok=False
        rows[name]=row
    valid=data.get('available') is True and stamp>0 and schema_ok and set(rows)==NAMES
    attention=not valid or any(row.get('state') not in ['healthy','expected_offline','findings'] for row in rows.values())
    lines=[f'daemon_monitoring_supervisor_available {int(valid)}',
           f'daemon_monitoring_supervisor_timestamp_seconds {stamp}',
           f'daemon_monitoring_supervisor_attention {int(attention)}']
    for name in sorted(NAMES):
        row=rows.get(name,{});state=row.get('state','missing')
        count=row.get('finding_count',0) if valid else 0
        lines.append(f'daemon_monitoring_source_healthy{{source="{name}"}} {int(valid and state in ["healthy","findings"])}')
        lines.append(f'daemon_monitoring_source_expected_offline{{source="{name}"}} {int(valid and state=="expected_offline")}')
        lines.append(f'daemon_monitoring_source_findings{{source="{name}"}} {count}')
    return lines
