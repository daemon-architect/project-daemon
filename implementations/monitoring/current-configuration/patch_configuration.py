"""Narrow R69.13→R69.14 current-configuration projection and finding policy."""
UI=r'''function configurationValidation(c){
 if(!c)return '';
 const u=c.units,a=c.antivirus,p=c.account_permissions,b=c.boot_metadata;
 const ok=c.available===true&&c.state==='passed';
 const reasons={unit_inventory_invalid:'Unit inventory is invalid',unit_path_invalid:'Unit inventory contains an unsafe path',unit_type_invalid:'A selected unit has an unsupported type',unsafe_unit_permissions:'A unit has unsafe ownership or write permissions',unit_inventory_unavailable:'No current local definitions could be verified',local_unit_inventory_excess:'Unit inventory exceeds the bounded limit',unit_load_unavailable:'A current definition cannot be loaded',manager_definition_stale:'systemd requires a definition reload',unit_definition_review:'Native unit validation reported an error or warning',unit_inventory_changed:'Unit content changed during validation',unsafe_configuration_file:'Configuration ownership, permissions or type needs review',configuration_changed:'Configuration changed during validation',unreviewed_antivirus_configuration:'Antivirus options differ from the reviewed profile',antivirus_configuration_invalid:'Antivirus mirror or frequency needs review',antivirus_update_owner_unavailable:'Signature updater is missing, inactive or disabled',antivirus_definition_age_unknown:'Definition timestamp could not be verified',antivirus_definitions_stale_or_future:'Definitions are stale or the timestamp is in the future',account_metadata_missing:'A required account database is missing',account_file_permissions_review:'Account database ownership, permissions or ACL needs review',boot_environment_schema_changed:'Boot environment has unknown or duplicate variables',boot_environment_incomplete:'Saved entry or boot marker is invalid',saved_boot_entry_missing:'The saved boot entry is missing',saved_boot_entry_unsafe:'The saved boot entry has unsafe metadata',boot_environment_unreadable:'Native boot environment could not be read',native_check_unavailable:'Native check could not finish'};
 const why=r=>reasons[r?.reason]||'Evidence unavailable or needs review';
 const row=(label,value,passed)=>'<tr><th scope="row">'+esc(label)+'</th><td>'+esc(value)+'</td><td>'+status(passed?'Passed':'Review required',passed?'good':'warn')+'</td></tr>';
 const lines=row('Local unit definitions',u?.state==='passed'?u.unit_definitions+' definitions / '+u.local_fragments+' fragments; manager definitions current':why(u),u?.state==='passed')+row('Antivirus updates',a?.state==='passed'?'Official mirror; updater enabled and active; '+a.checks_per_day+' checks/day; definitions '+Math.round(a.signature_age_seconds/3600)+' h old at check':why(a),a?.state==='passed')+row('Account file permissions',p?.state==='passed'?p.protected_account_files+' protected files; credential values unread':why(p),p?.state==='passed')+row('Saved boot entry',b?.state==='passed'?'Entry present; native success marker '+b.boot_success_marker:why(b),b?.state==='passed');
 return '<details class="configuration-validation"><summary>Current configuration · '+(ok?'Checks passed':'Review required')+' · '+(Number.isFinite(c.observed_at)?esc(clock(c.observed_at)):'Observation unavailable')+'</summary><div class="table-scroll"><table><thead><tr><th>Check</th><th>Observed result</th><th>Status</th></tr></thead><tbody>'+lines+'</tbody></table></div><p>The existing daily integrity job owns these checks. Boot markers record native boot metadata; application and restore checks remain separate. Current conformance does not approve historical changes or accept an integrity baseline.</p></details>';
}
'''
def patch_probe(s,forwarding):
 marker='def native_integrity_evidence(value, observed, source, now):'
 if s.count(marker)!=1 or 'def configuration_evidence(' in s:raise ValueError('Unexpected collector base')
 s=s.replace(marker,forwarding+'\n'+marker,1)
 old="'provenance_context':provenance_context_evidence(value.get('provenance_context'),now)}"
 new="'provenance_context':provenance_context_evidence(value.get('provenance_context'),now),'configuration_validation':configuration_evidence(value['configuration_validation'],now) if 'configuration_validation' in value else None}"
 if s.count(old)!=1:raise ValueError('Unexpected projection boundary')
 s=s.replace(old,new,1)
 marker="    if value['metadata']['metadata_unavailable']:"
 if s.count(marker)!=1:raise ValueError('Unexpected finding policy')
 extra="    current=value.get('configuration_validation')\n    if current is not None and (current.get('available') is not True or current.get('state')!='passed'):\n        out.append({'unit':'daemon-integrity-triage.service','kind':'security_finding','reason':'Current configuration validation needs review; baseline unchanged'})\n"
 return s.replace(marker,extra+marker,1)

def patch_script(s):
 if s.count("const PHOENIX_UI_VERSION='R69.13';")!=1 or 'function configurationValidation(' in s:raise ValueError('Unexpected interface base')
 marker='function nativeIntegrityValidation(v){'
 if s.count(marker)!=1:raise ValueError('Unexpected validation renderer')
 s=s.replace(marker,UI+'\n'+marker,1)
 marker=" return provenanceContext(v.provenance_context)+'<div class=\"integrity-validation-summary\">"
 if s.count(marker)!=1:raise ValueError('Unexpected validation return')
 return s.replace(marker," return configurationValidation(v.configuration_validation)+provenanceContext(v.provenance_context)+'<div class=\"integrity-validation-summary\">",1).replace("const PHOENIX_UI_VERSION='R69.13';","const PHOENIX_UI_VERSION='R69.14';",1)

def patch_index(s):
 import re
 for a,b in [('>Version R69.13</button>','>Version R69.14</button>'),('Phoenix Version R69.13</h2>','Phoenix Version R69.14</h2>')]:
  if s.count(a)!=1:raise ValueError('Unexpected release header')
  s=s.replace(a,b,1)
 s,n=re.subn(r'(/next/command\.js\?v=)[^"\s]+',r'\g<1>configuration-validation-R69.14',s)
 if n!=1:raise ValueError('Unexpected script asset')
 marker='<h3>R69.13'
 if s.count(marker)!=1:raise ValueError('Unexpected release history')
 return s.replace(marker,'<h3>R69.14 — Current configuration checks</h3><p>Existing native integrity jobs validate installed local unit definitions, manager reload state, official antivirus updating, account-file permissions and saved boot-entry metadata. Removed historical units remain separate from current runtime. Details expand beside retained findings.</p>'+marker,1)
