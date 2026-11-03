"""Exact-anchor R69.12 -> R69.13; no bulk replacement of deployed source."""
UI=r'''function provenanceContext(c){
 if(!c)return '';
 const ca=c.certificate_retirement,p=c.publisher_layout;
 let text='<div class="provenance-context"><p><strong>Package change evidence</strong></p>';
 text+=ca?.state==='signed_package_retirement'?'<p><strong>Certificate package:</strong> '+esc(ca.retired_paths)+' retired paths explained by signed old/new packages and a completed native upgrade. All '+esc(ca.historical_pem_matches)+' original PEM hashes match the old signed source; '+esc(ca.associated_hash_aliases)+' alias names correspond to those certificates. Current trust packages verify. · '+esc(clock(ca.observed_at))+'</p>':'<p>Certificate retirement evidence needs review; no removal is automatically accepted.</p>';
 if(p?.state==='native_update_layout_consistent')text+='<p><strong>Prowlarr update layout:</strong> '+esc(p.runtime_matches)+' installed runtime files match the verified publisher bundle. The '+esc(p.updater_missing)+' absent updater files are consistent with this release’s built-in updater: upstream source moves the updater out before mirroring the application. The ordered local update log records successful completion. · '+esc(clock(p.observed_at))+' · Reference '+esc(clock(p.reference_observed_at))+'</p>';
 else if(p?.state!=='not_applicable')text+='<p>Prowlarr layout evidence needs review; runtime or updater differences remain unresolved.</p>';
 return text+'<p>Original AIDE findings remain visible. These checks do not accept a baseline, establish the exact historical actor, prove malware absence or restore retired trust roots. Historical alias targets were not captured.</p></div>';
}
'''
def patch_probe(s,forwarding):
 marker='def native_integrity_evidence(value, observed, source, now):'
 if s.count(marker)!=1 or 'def provenance_context_evidence(' in s:raise ValueError('Unexpected probe base')
 s=s.replace(marker,forwarding+'\n'+marker,1)
 old="'baseline_changed':False}\n    except (KeyError,TypeError,ValueError,AssertionError,OverflowError):return {'available':False}"
 new="'baseline_changed':False,'provenance_context':provenance_context_evidence(value.get('provenance_context'),now)}\n    except (KeyError,TypeError,ValueError,AssertionError,OverflowError):return {'available':False}"
 if s.count(old)!=1:raise ValueError('Unexpected aggregate boundary')
 return s.replace(old,new,1)

def patch_script(s):
 if s.count("const PHOENIX_UI_VERSION='R69.12';")!=1 or 'function provenanceContext(' in s:raise ValueError('Unexpected UI base')
 anchor='function nativeIntegrityValidation(v){'
 if s.count(anchor)!=1:raise ValueError('Unexpected validation renderer')
 s=s.replace(anchor,UI+'\n'+anchor,1)
 anchor=" return '<div class=\"integrity-validation-summary\">"
 if s.count(anchor)!=1:raise ValueError('Unexpected validation return')
 return s.replace(anchor," return provenanceContext(v.provenance_context)+'<div class=\"integrity-validation-summary\">",1).replace("const PHOENIX_UI_VERSION='R69.12';","const PHOENIX_UI_VERSION='R69.13';",1)

def patch_index(s):
 for a,b in [('>Version R69.12</button>','>Version R69.13</button>'),('Phoenix Version R69.12</h2>','Phoenix Version R69.13</h2>')]:
  if s.count(a)!=1:raise ValueError('Unexpected release display')
  s=s.replace(a,b,1)
 import re
 s,n=re.subn(r'(/next/command\.js\?v=)[^"\s]+',r'\g<1>package-evidence-R69.13',s)
 if n!=1:raise ValueError('Unexpected script asset')
 marker='<h3>R69.12'
 if s.count(marker)!=1:raise ValueError('Unexpected release history')
 return s.replace(marker,'<h3>R69.13 — Package change evidence</h3><p>Recurring native checks connect retained integrity findings to signed certificate-package retirements and verified built-in updater behavior. Unknown, changed or stale evidence remains visible for review; original baselines are not accepted.</p>'+marker,1)
