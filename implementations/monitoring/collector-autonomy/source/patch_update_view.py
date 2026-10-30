"""R69.5: use current per-member activation evidence for grouped update owners."""
def patch_script(source):
    old=""" const rebootFresh=h=>fresh&&h.reboot_status?.available&&Date.now()/1000-Number(h.reboot_status.observed_at||0)<1800;
 const reboots=hosts.filter(h=>rebootFresh(h)&&h.reboot_status.required===true).length;"""
    new=""" const rebootEvidence=h=>h.role==='core'?(Array.isArray(h.reboot_members)?h.reboot_members:[]):(h.reboot_status?[h.reboot_status]:[]);
 const rebootFresh=h=>fresh&&rebootEvidence(h).length>0&&rebootEvidence(h).every(r=>r.available===true&&Date.now()/1000-Number(r.observed_at||0)>=-5&&Date.now()/1000-Number(r.observed_at||0)<1800);
 const reboots=hosts.filter(h=>rebootFresh(h)&&rebootEvidence(h).some(r=>r.required===true)).length;"""
    assert source.count(old)==1
    source=source.replace(old,new)
    old="'<p>Current reboot evidence is not collected for every member of this rollout group.</p>'"
    new="(rebootFresh(h)?'<p><strong>Current kernel and reboot-marker checks:</strong> '+rebootEvidence(h).length+' members checked; '+rebootEvidence(h).filter(r=>r.required===true).length+' require coordinated activation. Per-member evidence is listed below.</p>':'<p>Current reboot evidence is unavailable or stale for one or more members of this rollout group.</p>')"
    assert source.count(old)==1
    source=source.replace(old,new)
    old="rebootFresh(h)&&h.reboot_status.required===true?"
    new="rebootFresh(h)&&rebootEvidence(h).some(r=>r.required===true)?"
    assert source.count(old)==1
    source=source.replace(old,new)
    assert source.count("const PHOENIX_UI_VERSION='R69.4';")==1
    return source.replace("const PHOENIX_UI_VERSION='R69.4';","const PHOENIX_UI_VERSION='R69.5';")

def patch_index(source):
    old='/next/command.js?v=release-identity-R69.3'
    assert source.count(old)==1
    source=source.replace(old,'/next/command.js?v=collector-autonomy-R69.5')
    source=source.replace('>Version R66</button>','>Version R69.5</button>')
    source=source.replace('<h2>Phoenix Version R66</h2>','<h2>Phoenix Version R69.5</h2>')
    marker='<h3>Retained release ledger</h3>'
    assert source.count(marker)==1
    entry='<h3>R69.5 — Collector supervision and update activation evidence</h3><p>Shared collector contracts, independent freshness monitoring, bounded recovery and per-member kernel activation checks. Update readiness remains distinct from successful installation.</p>'
    source=source.replace('Current release and verification ↗','Historical R66 source snapshot and verification ↗')
    return source.replace(marker,entry+marker)
