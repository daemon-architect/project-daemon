"""Whitelist current configuration facts; no names, raw diagnostics or credentials."""
import math
REASONS=frozenset({'unit_path_invalid', 'account_metadata_missing', 'saved_boot_entry_missing', 'unit_inventory_changed', 'antivirus_update_owner_unavailable', 'unsafe_unit_permissions', 'local_unit_inventory_excess', 'boot_environment_unreadable', 'native_check_unavailable', 'antivirus_definitions_stale_or_future', 'configuration_changed', 'unit_load_unavailable', 'manager_definition_stale', 'antivirus_definition_age_unknown', 'unit_inventory_unavailable', 'boot_environment_schema_changed', 'unreviewed_antivirus_configuration', 'unit_type_invalid', 'account_file_permissions_review', 'unsafe_configuration_file', 'unit_inventory_invalid', 'saved_boot_entry_unsafe', 'boot_environment_incomplete', 'antivirus_configuration_invalid', 'unit_definition_review'})

def configuration_evidence(value,now):
 def stamp(n):return type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=36*3600
 def count(n,low,high):return type(n) is int and low<=n<=high
 try:
  if not isinstance(value,dict) or value.get('schema_version')!=1 or value.get('baseline_accepted') is not False or value.get('historical_changes_approved') is not False or value.get('state') not in ['passed','review_required'] or not stamp(value.get('observed_at')):raise ValueError()
  out={'available':True,'observed_at':value['observed_at'],'baseline_accepted':False,'historical_changes_approved':False,'state':value['state']}
  for key in ['units','antivirus','account_permissions','boot_metadata']:
   row=value[key]
   if not isinstance(row,dict) or not stamp(row.get('observed_at')):raise ValueError()
   state=row.get('state')
   if state=='review_required':
    if row.get('reason') not in REASONS:raise ValueError()
    out[key]={'state':state,'observed_at':row['observed_at'],'reason':row['reason']};out['available']=False;continue
   if state!='passed':raise ValueError()
   if key=='units':
    if not count(row.get('unit_definitions'),1,200) or not count(row.get('local_fragments'),row['unit_definitions'],2000) or row.get('manager_reload_required') is not False:raise ValueError()
    keys=['unit_definitions','local_fragments']
   elif key=='antivirus':
    if not count(row.get('checks_per_day'),1,24) or not count(row.get('signature_age_seconds'),0,48*3600) or row.get('update_daemon_active_enabled') is not True or row.get('official_mirror') is not True:raise ValueError()
    keys=['checks_per_day','signature_age_seconds']
   elif key=='account_permissions':
    if not count(row.get('protected_account_files'),4,6) or row.get('credential_values_read') is not False:raise ValueError()
    keys=['protected_account_files']
   else:
    if type(row.get('boot_success_marker')) is not int or row['boot_success_marker'] not in [0,1] or type(row.get('boot_indeterminate_present')) is not bool or row.get('saved_entry_present') is not True or row.get('boot_configuration_changed') is not False:raise ValueError()
    keys=['boot_success_marker','saved_entry_present']
   out[key]={'state':state,'observed_at':row['observed_at'],**{k:row[k] for k in keys}}
  if (out['state']=='passed')!=out['available']:raise ValueError()
  return out
 except (KeyError,TypeError,ValueError,OverflowError,AttributeError):return {'available':False,'state':'review_required'}
