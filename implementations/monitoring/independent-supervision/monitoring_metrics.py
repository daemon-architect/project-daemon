"""Aggregate monitoring health for independent Prometheus evaluation; no secrets or media data."""
import math
NAMES={'hypervisor_updates','witness','wazuh','delivery','network','deep','plex_usage','plex_health','media_health','media_pipeline','inventory','network_paths','storage','scanner','defense_checks'}
def metrics(data):
    try:
        stamp=float(data.get('observed_at',0))
        if not math.isfinite(stamp) or stamp<0:stamp=0
    except (TypeError,ValueError):stamp=0
    checks=data.get('checks',[])
    if not isinstance(checks,list):checks=[]
    rows={x.get('name'):x for x in checks if isinstance(x,dict) and x.get('name') in NAMES}
    valid=data.get('available') is True and stamp>0 and set(rows)==NAMES
    lines=[f'daemon_monitoring_supervisor_available {int(valid)}',f'daemon_monitoring_supervisor_timestamp_seconds {stamp}',f'daemon_monitoring_supervisor_attention {int(not valid or any(x.get("state") not in ("healthy","expected_offline") for x in rows.values()))}']
    for name in sorted(NAMES):
        state=rows.get(name,{}).get('state','missing')
        lines.append(f'daemon_monitoring_source_healthy{{source="{name}"}} {int(valid and state=="healthy")}')
        lines.append(f'daemon_monitoring_source_expected_offline{{source="{name}"}} {int(valid and state=="expected_offline")}')
    return lines
