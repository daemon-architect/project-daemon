"""Validated fixed-registry monitoring metrics; findings survive unrelated faults."""
import math
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'usr/local/lib/daemon'))
from monitoring_contracts import NAMES

def metrics(data,now=None):
    now=time.time() if now is None else now
    if not isinstance(data,dict):data={}
    value=data.get('observed_at');stamp=0.0
    try:
        if type(value) in [int,float] and math.isfinite(value) and 0<value<=now:stamp=float(value)
    except (ValueError,OverflowError):pass
    checks=data.get('checks',[])
    if not isinstance(checks,list):checks=[]
    rows={};schema_ok=True;findings={}
    for row in checks[:1024]:
        name=row.get('name') if isinstance(row,dict) else None
        if not isinstance(name,str) or name not in NAMES:schema_ok=False;continue
        count=row.get('finding_count',0);count_ok=type(count) is int and 0<=count<=1000000
        if count_ok:findings[name]=max(findings.get(name,0),count)
        if name in rows:schema_ok=False;continue
        if row.get('state') not in ['healthy','attention','expected_offline','findings']:schema_ok=False
        if not count_ok or (row.get('state')=='findings' and not count):schema_ok=False
        rows[name]=row
    if len(checks)>1024:schema_ok=False
    valid=data.get('available') is True and stamp>0 and schema_ok and set(rows)==NAMES
    fresh=valid and 0<=now-stamp<=180
    attention=not fresh or any(row.get('state') not in ['healthy','expected_offline','findings'] for row in rows.values())
    lines=[f'daemon_monitoring_supervisor_available {int(valid)}',f'daemon_monitoring_supervisor_timestamp_seconds {stamp}',f'daemon_monitoring_supervisor_attention {int(attention)}',f'daemon_monitoring_supervisor_fresh {int(fresh)}']
    for name in sorted(NAMES):
        row=rows.get(name,{});state=row.get('state','missing')
        lines.append(f'daemon_monitoring_source_healthy{{source="{name}"}} {int(fresh and state in ["healthy","findings"])}')
        lines.append(f'daemon_monitoring_source_expected_offline{{source="{name}"}} {int(fresh and state=="expected_offline")}')
        lines.append(f'daemon_monitoring_source_findings{{source="{name}"}} {findings.get(name,0)}')
    return lines
