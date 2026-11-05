"""Strict aggregate projections for public-trust and verification readiness."""
import math,re

def trust_evidence(value,now,report):
 def count(n,limit=20000):return type(n) is int and 0<=n<=limit
 def stamp(n):return type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=36*3600
 try:
  if not isinstance(value,dict) or value.get('schema')!='daemon.trust-policy.v1' or value.get('available') is not True or not stamp(value.get('observed_at')) or value.get('baseline_accepted') is not False or value.get('system_trust_changed') is not False or value.get('baseline_unchanged') is not True:raise ValueError()
  if value.get('state') not in ['current_policy_verified','review_required'] or value.get('source_report')!=report or not isinstance(report,str) or not re.fullmatch(r'\d{8}T\d{6}Z',report):raise ValueError()
  keys=['unapproved_local_policy_inputs','unapproved_vendor_policy_inputs','local_anchor_count','unrecognized_local_anchor_count','derived_certificates','missing_historical_trust_paths','missing_paths_still_required','missing_paths_outside_current_policy']
  if not all(count(value.get(k)) for k in keys) or value['missing_paths_still_required']+value['missing_paths_outside_current_policy']!=value['missing_historical_trust_paths']:raise ValueError()
  vendor=value['vendor_sources']
  if not count(vendor.get('checked')) or vendor['checked']<3 or not count(vendor.get('mismatches')) or vendor['mismatches']>vendor['checked'] or type(value.get('legacy_policy_link_verified')) is not bool:raise ValueError()
  out={k:value[k] for k in keys};out.update(available=True,state=value['state'],observed_at=value['observed_at'],source_report=report,baseline_accepted=False,system_trust_changed=False,vendor_sources={k:vendor[k] for k in ['checked','mismatches']},legacy_policy_link_verified=value['legacy_policy_link_verified'])
  for k in ['derived_export','compatibility_links']:
   v=value[k]
   if not isinstance(v,dict) or set(v)!={'missing','unexpected','different'} or not all(count(n) for n in v.values()):raise ValueError()
   out[k]={n:v[n] for n in ['missing','unexpected','different']}
  clean=out['legacy_policy_link_verified'] and not vendor['mismatches'] and not any(out[k] for k in ['unapproved_local_policy_inputs','unapproved_vendor_policy_inputs','unrecognized_local_anchor_count','missing_paths_still_required']) and not any(sum(out[k].values()) for k in ['derived_export','compatibility_links'])
  if (out['state']=='current_policy_verified')!=clean:raise ValueError()
  return out
 except (KeyError,TypeError,ValueError,AttributeError,OverflowError):return {'available':False,'state':'unavailable'}

def readiness_evidence(value,now):
 states={'ready','evidence_current','blocked_security_review','waiting_signatures','waiting_resources','retry_budget','retry_cooldown'}
 try:
  if not isinstance(value,dict) or value.get('schema')!='daemon.reference-readiness.v1' or value.get('available') is not True or value.get('baseline_accepted') is not False or value.get('state') not in states:raise ValueError()
  t=value.get('observed_at')
  if type(t) not in [int,float] or not math.isfinite(t) or not 0<=now-t<=3600:raise ValueError()
  exact={'attempt_budget_per_24h':3,'retry_cooldown_seconds':7200,'signature_age_limit_seconds':172800,'refresh_after_seconds':79200}
  if any(type(value.get(k)) is not int or value[k]!=v for k,v in exact.items()) or type(value.get('recent_attempts')) is not int or not 0<=value['recent_attempts']<=3:raise ValueError()
  return {'available':True,'state':value['state'],'observed_at':t,'recent_attempts':value['recent_attempts'],**exact,'check_interval_seconds':900,'jitter_seconds':120,'baseline_accepted':False}
 except (KeyError,TypeError,ValueError,AttributeError,OverflowError):return {'available':False,'state':'unavailable'}
