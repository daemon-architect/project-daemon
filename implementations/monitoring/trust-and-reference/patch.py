"""Scoped current-owner transforms; reject unknown or already-patched input."""
from pathlib import Path
TRUST_UI=r'''
function trustPolicy(v){
 if(!v)return '';
 if(v.available!==true)return '<p class="trust-policy-summary">Current trust-policy check unavailable; original integrity review remains open.</p>';
 const n=(v.derived_export?.missing||0)+(v.derived_export?.unexpected||0)+(v.derived_export?.different||0)+(v.compatibility_links?.missing||0)+(v.compatibility_links?.unexpected||0)+(v.compatibility_links?.different||0);
 return '<details class="trust-policy-summary"><summary>Public trust policy · '+esc(v.state==='current_policy_verified'?'Verified current exports':'Review required')+'</summary><p>'+esc(v.derived_certificates)+' derived certificates; '+esc(v.vendor_sources?.checked)+' vendor files checked against installed RPM metadata; '+esc(n)+' export/link discrepancies. '+esc(clock(v.observed_at))+'</p><p>'+esc(v.missing_historical_trust_paths)+' historical missing paths: '+esc(v.missing_paths_still_required)+' required by current policy, '+esc(v.missing_paths_outside_current_policy)+' outside current policy. Local anchors: '+esc(v.local_anchor_count)+' present, '+esc(v.unrecognized_local_anchor_count)+' unrecognized.</p><p>Native extraction runs in a temporary directory. System trust and AIDE baseline stay unchanged; current-policy consistency does not approve historical removals.</p></details>';
}
function referenceReadiness(v){
 if(!v)return '';
 if(v.available!==true)return '<p class="reference-readiness-summary">Verification retry status unavailable or older than one hour; no successful retry inferred.</p>';
 const labels={ready:'Verification permitted; completion requires its result',evidence_current:'Evidence current; redundant verification skipped',blocked_security_review:'Security review required; retry blocked',waiting_signatures:'Waiting for current antivirus definitions',waiting_resources:'Waiting for memory or working space',retry_budget:'Daily retry budget reached',retry_cooldown:'Waiting for retry cooldown'};
 return '<p class="reference-readiness-summary"><strong>'+esc(labels[v.state]||'Review required')+'</strong> · '+esc(clock(v.observed_at))+'<br>Readiness checked every 15 minutes with up to 2 minutes jitter; at most 3 verification starts per 24 hours and 2 hours between retries. '+esc(v.recent_attempts)+' starts recorded in the last 24 hours. Completed evidence refreshes after 22 hours.</p>';
}
'''
def probe(source):
 if 'def trust_evidence(' in source:raise ValueError('Already patched')
 anchor='def native_integrity_evidence(value, observed, source, now):'
 assert source.count(anchor)==1
 source=source.replace(anchor,(Path(__file__).parent/'forwarding.py').read_text()+'\n'+anchor,1)
 old="'configuration_validation':configuration_evidence(value['configuration_validation'],now) if 'configuration_validation' in value else None}"
 assert source.count(old)==1
 source=source.replace(old,old[:-1]+",'trust_policy':trust_evidence(value['trust_policy'],now,__import__('datetime').datetime.fromtimestamp(source,__import__('datetime').timezone.utc).strftime('%Y%m%dT%H%M%SZ')) if 'trust_policy' in value else None}",1)
 anchor="    if value['metadata']['metadata_unavailable']:"
 assert source.count(anchor)==1
 source=source.replace(anchor,"    trust=value.get('trust_policy')\n    if trust is not None and (trust.get('available') is not True or trust.get('state')!='current_policy_verified'):\n        out.append({'unit':'daemon-integrity-triage.service','kind':'security_finding','reason':'Current public trust policy needs review; original baseline unchanged'})\n"+anchor,1)
 old="out['application_provenance']=provenance_evidence(json.loads(path.read_text()),now)"
 assert source.count(old)==1
 source=source.replace(old,old+"\n                ready=path.parent/'readiness-current.json'\n                if ready.exists():\n                    st=ready.lstat()\n                    if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>65536:raise ValueError()\n                    out['application_provenance']['readiness']=readiness_evidence(json.loads(ready.read_text()),now)",1)
 compile(source,'automation_probe.py','exec');return source

def script(source):
 assert source.count("const PHOENIX_UI_VERSION='R69.16';")==1 and 'function trustPolicy(' not in source
 source=source.replace("const PHOENIX_UI_VERSION='R69.16';","const PHOENIX_UI_VERSION='R69.17';",1)
 anchor='function nativeIntegrityValidation(v){';assert source.count(anchor)==1
 source=source.replace(anchor,TRUST_UI+'\n'+anchor,1)
 old='return configurationValidation(v.configuration_validation)+provenanceContext(v.provenance_context)+';assert source.count(old)==1
 source=source.replace(old,'return trustPolicy(v.trust_policy)+configurationValidation(v.configuration_validation)+provenanceContext(v.provenance_context)+',1)
 old="return '<div class=\"application-provenance-summary\"><p>";assert source.count(old)==1
 source=source.replace(old,"return referenceReadiness(p.readiness)+'<div class=\"application-provenance-summary\"><p>",1);return source

def index(source):
 assert source.count('>Version R69.16</button>')==1 and source.count('Phoenix Version R69.16</h2>')==1
 source=source.replace('>Version R69.16</button>','>Version R69.17</button>').replace('Phoenix Version R69.16</h2>','Phoenix Version R69.17</h2>')
 old='command.js?v=anomaly-evidence-R69.16';assert source.count(old)==1
 source=source.replace(old,'command.js?v=trust-readiness-R69.17',1)
 marker='<h3>R69.14';assert source.count(marker)==1
 return source.replace(marker,'<h3>R69.17 — Trust and verification readiness</h3><p>Read-only native trust-policy checks and bounded dependency recovery for publisher verification, with current evidence behind retained integrity findings.</p>'+marker,1)
