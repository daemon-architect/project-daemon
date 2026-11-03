"""Strict aggregate-only management boundary for native provenance context."""
import math

def provenance_context_evidence(value,now):
 def stamp(n,age=36*3600):return type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=age
 try:
  if not isinstance(value,dict) or value.get('schema_version')!=1 or value.get('baseline_accepted') is not False or not stamp(value.get('observed_at')):raise ValueError()
  out={'available':True,'observed_at':value['observed_at'],'baseline_accepted':False}
  for key in ['certificate_retirement','publisher_layout']:
   row=value[key]
   if not isinstance(row,dict) or row.get('baseline_accepted') is not False:raise ValueError()
   state=row.get('state')
   if state=='review_required':out[key]={'state':state};out['available']=False;continue
   if state=='not_applicable' and key=='publisher_layout':out[key]={'state':state};continue
   if not stamp(row.get('observed_at')):raise ValueError()
   if key=='certificate_retirement':
    counts={'retired_paths':175,'historical_pem_matches':35,'associated_hash_aliases':140}
    if state!='signed_package_retirement' or any(type(row.get(k)) is not int or row[k]!=n for k,n in counts.items()) or any(row.get(k) is not True for k in ['current_trust_packages_verified','completed_upgrade_verified','original_baseline_unchanged']):raise ValueError()
    out[key]={'state':state,'observed_at':row['observed_at'],**counts}
   else:
    counts={'runtime_matches':512,'updater_missing':242}
    if state!='native_update_layout_consistent' or any(type(row.get(k)) is not int or row[k]!=n for k,n in counts.items()) or not stamp(row.get('reference_observed_at'),48*3600) or not stamp(row.get('update_log_modified_at'),10*365*86400):raise ValueError()
    out[key]={'state':state,'observed_at':row['observed_at'],'reference_observed_at':row['reference_observed_at'],'update_log_modified_at':row['update_log_modified_at'],**counts}
  return out
 except (KeyError,TypeError,ValueError,OverflowError,AttributeError):return {'available':False}
