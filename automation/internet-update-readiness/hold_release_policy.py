"""Release only the documented migration hold after current safety evidence."""
LEGACY_REASON='Arrakis encryption migration; clear only after final dependency and service acceptance'
REQUIRED=frozenset({'controller_source_verified','migration_current','production_encrypted_accepted','scheduled_recovery_passed','postboot_accepted','host_boot_and_cohort_verified','core_recovery_verified','media_backups_verified','guardian_current','critical_dependencies_healthy','workflow_healthy','functional_checks_healthy','hypervisor_not_held','installation_overrides_absent','plex_scan_gate_verified','managed_scope_unchanged'})
def require_release(reason,held,gates):
 if reason!=LEGACY_REASON or held is not True:raise ValueError('Not the expected legacy migration hold')
 if set(gates)!=REQUIRED:raise ValueError('Missing or unknown hold dependency')
 if any(value is not True for value in gates.values()):raise ValueError('Current hold dependencies did not pass')
 return True
