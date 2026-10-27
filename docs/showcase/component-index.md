# Source component catalogue

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

This index began with tracked files on main at the start of the 24 October review and now includes the subsequently recovered deployed simulator controller. It lists 70 in-scope component directories. Links go straight to source, tests and each component's deployment/acceptance guide. A file existing is not proof it was deployed or that a whole-environment build works. Historical components retain their dates; consult the current acceptance register before reusing code. Private operational dependencies are not invented or exported.


[System handbooks](../infrastructure/README.md) · [Connection register](../infrastructure/connections.md) · [Script walkthroughs](../reference/automation.md) · [Decisions](../decisions/README.md)

## Security evidence and hardening

| Component and runbook | Representative source | Test files |
|---|---|---|
| [enterprise-security-assurance](../../automation/enterprise-security-assurance/README.md) | See component guide; no standalone file in this index | See component guide; no standalone file in this index |
| [enterprise-audit-collection](../../implementations/enterprise-audit-collection/README.md) | [audit_collect.py](../../implementations/enterprise-audit-collection/audit_collect.py) · [audit_metadata.py](../../implementations/enterprise-audit-collection/audit_metadata.py) | See component guide; no standalone file in this index |
| [enterprise-audit-delivery](../../implementations/enterprise-audit-delivery/README.md) | [add_watches.py](../../implementations/enterprise-audit-delivery/add_watches.py) · [connect_collector.py](../../implementations/enterprise-audit-delivery/connect_collector.py) · [probe.py](../../implementations/enterprise-audit-delivery/probe.py) | See component guide; no standalone file in this index |
| [enterprise-delivery-proof](../../implementations/enterprise-delivery-proof/README.md) | [agent_guard.py](../../implementations/enterprise-delivery-proof/agent_guard.py) · [aggregate.py](../../implementations/enterprise-delivery-proof/aggregate.py) · [audit_privilege.py](../../implementations/enterprise-delivery-proof/audit_privilege.py) | [test_delivery.py](../../implementations/enterprise-delivery-proof/test_delivery.py) · [test_guard.py](../../implementations/enterprise-delivery-proof/test_guard.py) |
| [enterprise-package-hardening](../../implementations/enterprise-package-hardening/README.md) | [order_assessment_database.py](../../implementations/enterprise-package-hardening/order_assessment_database.py) · [register_controller_root.py](../../implementations/enterprise-package-hardening/register_controller_root.py) · [remove_unused_telnet.py](../../implementations/enterprise-package-hardening/remove_unused_telnet.py) | [test_controller_root.py](../../implementations/enterprise-package-hardening/test_controller_root.py) · [test_kernel_retirement.py](../../implementations/enterprise-package-hardening/test_kernel_retirement.py) |
| [enterprise-runtime-acceptance](../../implementations/enterprise-runtime-acceptance/README.md) | [agent_guard.py](../../implementations/enterprise-runtime-acceptance/agent_guard.py) · [aggregate.py](../../implementations/enterprise-runtime-acceptance/aggregate.py) · [delivery_query.py](../../implementations/enterprise-runtime-acceptance/delivery_query.py) | [test_delivery.py](../../implementations/enterprise-runtime-acceptance/test_delivery.py) · [test_guest_activation.py](../../implementations/enterprise-runtime-acceptance/test_guest_activation.py) |
| [enterprise-security-pipeline](../../implementations/enterprise-security-pipeline/README.md) | [audit_detection.py](../../implementations/enterprise-security-pipeline/audit_detection.py) · [repair_indexer.py](../../implementations/enterprise-security-pipeline/repair_indexer.py) | See component guide; no standalone file in this index |
| [identity-hardening](../../implementations/identity-hardening/README.md) | [apply_bind_fixes.py](../../implementations/identity-hardening/apply_bind_fixes.py) · [identity_policy_audit.py](../../implementations/identity-hardening/identity_policy_audit.py) | See component guide; no standalone file in this index |
| [inventory-consistency](../../implementations/inventory-consistency/README.md) | [collector.patch](../../implementations/inventory-consistency/collector.patch) · [manager_package_resync.py](../../implementations/inventory-consistency/manager_package_resync.py) · [package_index_consistency.py](../../implementations/inventory-consistency/package_index_consistency.py) | [test_package_index_consistency.py](../../implementations/inventory-consistency/test_package_index_consistency.py) |
| [manager-security-coverage](../../implementations/manager-security-coverage/README.md) | [audit_config_permissions.py](../../implementations/manager-security-coverage/audit_config_permissions.py) · [enable_manager_scan.py](../../implementations/manager-security-coverage/enable_manager_scan.py) | See component guide; no standalone file in this index |
| [media-audit-acceptance](../../implementations/media-audit-acceptance/README.md) | [audit_collect.py](../../implementations/media-audit-acceptance/audit_collect.py) · [audit_metadata_followup.py](../../implementations/media-audit-acceptance/audit_metadata_followup.py) · [existing_media_security_updater.py](../../implementations/media-audit-acceptance/existing_media_security_updater.py) | See component guide; no standalone file in this index |
| [network-metadata-audit](../../implementations/network-metadata-audit/README.md) | [network_metadata_audit.py](../../implementations/network-metadata-audit/network_metadata_audit.py) · [probe.py](../../implementations/network-metadata-audit/probe.py) | See component guide; no standalone file in this index |
| [privilege-module-audit](../../implementations/privilege-module-audit/README.md) | [audit_privilege.py](../../implementations/privilege-module-audit/audit_privilege.py) · [collect_core_platform.py](../../implementations/privilege-module-audit/collect_core_platform.py) · [extend_detection_local.py](../../implementations/privilege-module-audit/extend_detection_local.py) | See component guide; no standalone file in this index |
| [ssh-preauth-limits](../../implementations/ssh-preauth-limits/README.md) | [ssh_preauth_limits.py](../../implementations/ssh-preauth-limits/ssh_preauth_limits.py) | See component guide; no standalone file in this index |
| [ssh-session-guard](../../implementations/ssh-session-guard/README.md) | [collect_pve_resources.py](../../implementations/ssh-session-guard/collect_pve_resources.py) · [rollback_session_guard.py](../../implementations/ssh-session-guard/rollback_session_guard.py) · [ssh_session_guard.py](../../implementations/ssh-session-guard/ssh_session_guard.py) | See component guide; no standalone file in this index |
| [user-action-hardening](../../implementations/user-action-hardening/README.md) | [login_notice.py](../../implementations/user-action-hardening/login_notice.py) · [user_action_audit.py](../../implementations/user-action-hardening/user_action_audit.py) · [user_action_detection.py](../../implementations/user-action-hardening/user_action_detection.py) | See component guide; no standalone file in this index |

## Network and storage

[RelayX native health source](../../implementations/relayx-health/README.md) now includes the current dynamic observer, pinned-SSH deployment/rollback tool, complete collector template, native units, parser/tests, indexed evidence and deployed screenshot. The earlier extraction preserves the historical port gap. [Script explanation](../reference/automation.md#relayx-native-health-and-hardening).

| Component and runbook | Representative source | Test files |
|---|---|---|
| [critical-path-timing](../../automation/critical-path-timing/README.md) | [build.py](../../automation/critical-path-timing/build.py) · [deploy.py](../../automation/critical-path-timing/deploy.py) · [timer-update.py](../../automation/critical-path-timing/timer-update.py) | See component guide; no standalone file in this index |
| [environment-controls](../../automation/environment-controls/README.md) | [build.py](../../automation/environment-controls/build.py) · [controls.js](../../automation/environment-controls/controls.js) · [deploy.py](../../automation/environment-controls/deploy.py) | See component guide; no standalone file in this index |
| [environment-evidence-fix](../../automation/environment-evidence-fix/README.md) | [build.py](../../automation/environment-evidence-fix/build.py) · [deploy.py](../../automation/environment-evidence-fix/deploy.py) · [paths.js](../../automation/environment-evidence-fix/paths.js) | See component guide; no standalone file in this index |
| [management-path-display](../../automation/management-path-display/README.md) | [build.py](../../automation/management-path-display/build.py) · [deploy.py](../../automation/management-path-display/deploy.py) | See component guide; no standalone file in this index |
| [migration-progress](../../automation/migration-progress/README.md) | [cumulative_progress.py](../../automation/migration-progress/cumulative_progress.py) · [install_progress_component.py](../../automation/migration-progress/install_progress_component.py) | [test_cumulative_progress.py](../../automation/migration-progress/test_cumulative_progress.py) |
| [proton-activation](../../automation/proton-activation/README.md) | [activation_receiver.py](../../automation/proton-activation/activation_receiver.py) · [activation_worker.py](../../automation/proton-activation/activation_worker.py) · [location.py](../../automation/proton-activation/location.py) | [test_activation.py](../../automation/proton-activation/test_activation.py) · [test_api.py](../../automation/proton-activation/test_api.py) |
| [proton-exit-display](../../automation/proton-exit-display/README.md) | [collector.py](../../automation/proton-exit-display/collector.py) · [command.js.patch](../../automation/proton-exit-display/command.js.patch) · [exit_identity.py](../../automation/proton-exit-display/exit_identity.py) | [test_exit_identity.py](../../automation/proton-exit-display/test_exit_identity.py) · [test_route_proof.py](../../automation/proton-exit-display/test_route_proof.py) |
| [proton-location](../../automation/proton-location/README.md) | [location.py](../../automation/proton-location/location.py) | [test_location.py](../../automation/proton-location/test_location.py) |
| [proton-monitoring](../../automation/proton-monitoring/README.md) | [check.py](../../automation/proton-monitoring/check.py) · [phoenix-path.patch](../../automation/proton-monitoring/phoenix-path.patch) | [test_check.py](../../automation/proton-monitoring/test_check.py) |
| [storage-network](../../automation/storage-network/README.md) | [collector.py](../../automation/storage-network/collector.py) · [observe.py](../../automation/storage-network/observe.py) · [panel.js](../../automation/storage-network/panel.js) | See component guide; no standalone file in this index |

## Phoenix interface and operator controls

| Component and runbook | Representative source | Test files |
|---|---|---|
| [agentless-coverage](../../automation/agentless-coverage/README.md) | [build.py](../../automation/agentless-coverage/build.py) · [deploy.py](../../automation/agentless-coverage/deploy.py) | See component guide; no standalone file in this index |
| [appliance-reporting](../../automation/appliance-reporting/README.md) | [build.py](../../automation/appliance-reporting/build.py) · [deploy.py](../../automation/appliance-reporting/deploy.py) · [routes.js](../../automation/appliance-reporting/routes.js) | See component guide; no standalone file in this index |
| [phoenix-browser-compatibility](../../automation/phoenix-browser-compatibility/README.md) | [api.js](../../automation/phoenix-browser-compatibility/api.js) · [request.js](../../automation/phoenix-browser-compatibility/request.js) | See component guide; no standalone file in this index |
| [phoenix-clarity](../../automation/phoenix-clarity/README.md) | [R48-build.py](../../automation/phoenix-clarity/R48-build.py) · [R48-clarity.js](../../automation/phoenix-clarity/R48-clarity.js) · [build.py](../../automation/phoenix-clarity/build.py) | See component guide; no standalone file in this index |
| [phoenix-context-flow](../../automation/phoenix-context-flow/README.md) | [coverage_health.py](../../automation/phoenix-context-flow/coverage_health.py) · [coverage_notifications.py](../../automation/phoenix-context-flow/coverage_notifications.py) · [index_coverage.py](../../automation/phoenix-context-flow/index_coverage.py) | [test_coverage_health.py](../../automation/phoenix-context-flow/test_coverage_health.py) · [test_notifications.py](../../automation/phoenix-context-flow/test_notifications.py) |
| [phoenix-navigation-coverage](../../automation/phoenix-navigation-coverage/README.md) | [coverage_health.py](../../automation/phoenix-navigation-coverage/coverage_health.py) · [integration.patch](../../automation/phoenix-navigation-coverage/integration.patch) | [test_coverage_health.py](../../automation/phoenix-navigation-coverage/test_coverage_health.py) |
| [phoenix-work-queue](../../automation/phoenix-work-queue/README.md) | [reconcile_history.py](../../automation/phoenix-work-queue/reconcile_history.py) · [release_manifest.py](../../automation/phoenix-work-queue/release_manifest.py) · [reminders.py](../../automation/phoenix-work-queue/reminders.py) | [test_queue.py](../../automation/phoenix-work-queue/test_queue.py) · [test_release_metadata.py](../../automation/phoenix-work-queue/test_release_metadata.py) |
| [phoenix-mobile-sidebar](../../implementations/phoenix-mobile-sidebar/README.md) | [ui.patch](../../implementations/phoenix-mobile-sidebar/ui.patch) | See component guide; no standalone file in this index |
| [phoenix-patch-evidence](../../implementations/phoenix-patch-evidence/README.md) | [ui.patch](../../implementations/phoenix-patch-evidence/ui.patch) | See component guide; no standalone file in this index |
| [phoenix-priority-review](../../implementations/phoenix-priority-review/README.md) | [indexer.py](../../implementations/phoenix-priority-review/indexer.py) · [ui.patch](../../implementations/phoenix-priority-review/ui.patch) | [test_index_access.py](../../implementations/phoenix-priority-review/test_index_access.py) |
| [phoenix-storage-retention](../../implementations/phoenix-storage-retention/README.md) | [monitor.py](../../implementations/phoenix-storage-retention/monitor.py) · [probe.py](../../implementations/phoenix-storage-retention/probe.py) · [view.js](../../implementations/phoenix-storage-retention/view.js) | See component guide; no standalone file in this index |
| [phoenix-update-results](../../implementations/phoenix-update-results/README.md) | [ui.patch](../../implementations/phoenix-update-results/ui.patch) | See component guide; no standalone file in this index |

## Updates and recovery

| Component and runbook | Representative source | Test files |
|---|---|---|
| [internet-update-readiness](../../automation/internet-update-readiness/README.md) | [coordinator.py](../../automation/internet-update-readiness/coordinator.py) · [guard.py](../../automation/internet-update-readiness/guard.py) · [panel.js](../../automation/internet-update-readiness/panel.js) | [test_policy.py](../../automation/internet-update-readiness/test_policy.py) |
| [controller-lvm-replacement](../../implementations/controller-lvm-replacement/README.md) | [activate_guest.py](../../implementations/controller-lvm-replacement/activate_guest.py) · [apply_final_acl.py](../../implementations/controller-lvm-replacement/apply_final_acl.py) · [collect_final_acl.py](../../implementations/controller-lvm-replacement/collect_final_acl.py) | See component guide; no standalone file in this index |
| [controller-update-headroom](../../implementations/controller-update-headroom/README.md) | [cache_cleanup.py](../../implementations/controller-update-headroom/cache_cleanup.py) | See component guide; no standalone file in this index |
| [core-activation-evidence](../../implementations/core-activation-evidence/README.md) | [core-coordinator.patch](../../implementations/core-activation-evidence/core-coordinator.patch) · [core_reboot_evidence.py](../../implementations/core-activation-evidence/core_reboot_evidence.py) | [test_core_reboot_evidence.py](../../implementations/core-activation-evidence/test_core_reboot_evidence.py) |
| [enterprise-library-activation](../../implementations/enterprise-library-activation/README.md) | [apply_library_fix.py](../../implementations/enterprise-library-activation/apply_library_fix.py) · [install_observer.py](../../implementations/enterprise-library-activation/install_observer.py) · [patch_observer.py](../../implementations/enterprise-library-activation/patch_observer.py) | [test_install.py](../../implementations/enterprise-library-activation/test_install.py) · [test_runtime.py](../../implementations/enterprise-library-activation/test_runtime.py) |
| [kernel-applicability](../../implementations/kernel-applicability/README.md) | [assessment.patch](../../implementations/kernel-applicability/assessment.patch) · [bound_kernel_retention.py](../../implementations/kernel-applicability/bound_kernel_retention.py) · [kernel_applicability.py](../../implementations/kernel-applicability/kernel_applicability.py) | [test_kernel_applicability.py](../../implementations/kernel-applicability/test_kernel_applicability.py) |
| [media-activation](../../implementations/media-activation/README.md) | See component guide; no standalone file in this index | See component guide; no standalone file in this index |
| [media-kernel-remediation](../../implementations/media-kernel-remediation/README.md) | [media_quiesce.py](../../implementations/media-kernel-remediation/media_quiesce.py) · [plex_kernel_acceptance.py](../../implementations/media-kernel-remediation/plex_kernel_acceptance.py) · [remove_unused_telnet.py](../../implementations/media-kernel-remediation/remove_unused_telnet.py) | [test_maintenance_guards.py](../../implementations/media-kernel-remediation/test_maintenance_guards.py) |
| [media-update-recovery](../../implementations/media-update-recovery/README.md) | [daemon-media-backup-replica.service](../../implementations/media-update-recovery/daemon-media-backup-replica.service) · [daemon-media-backup-replica.timer](../../implementations/media-update-recovery/daemon-media-backup-replica.timer) · [media_recovery.py](../../implementations/media-update-recovery/media_recovery.py) | [test_media_recovery.py](../../implementations/media-update-recovery/test_media_recovery.py) |
| [rolling-recovery-retention](../../implementations/rolling-recovery-retention/README.md) | [completion_verifier.py](../../implementations/rolling-recovery-retention/completion_verifier.py) | [test_verifier.py](../../implementations/rolling-recovery-retention/test_verifier.py) |
| [update-recovery-chain](../../implementations/update-recovery-chain/README.md) | [critical_replica.py](../../implementations/update-recovery-chain/critical_replica.py) · [expand_recovery.py](../../implementations/update-recovery-chain/expand_recovery.py) | [test_critical_replica.py](../../implementations/update-recovery-chain/test_critical_replica.py) |
| [verified-original-retirement](../../implementations/verified-original-retirement/README.md) | [retire_backup_snapshots.py](../../implementations/verified-original-retirement/retire_backup_snapshots.py) · [retire_originals_worker.py](../../implementations/verified-original-retirement/retire_originals_worker.py) | See component guide; no standalone file in this index |
| [workload-backup-retention](../../implementations/workload-backup-retention/README.md) | [prune_five.py](../../implementations/workload-backup-retention/prune_five.py) | See component guide; no standalone file in this index |

## Range, investigations and media

| Component and runbook | Representative source | Test files |
|---|---|---|
| [investigations](../../automation/investigations/README.md) | [worker.py](../../automation/investigations/worker.py) | See component guide; no standalone file in this index |
| [media-signature-updates](../../automation/media-signature-updates/README.md) | [configure.py](../../automation/media-signature-updates/configure.py) | See component guide; no standalone file in this index |
| [packet-evidence](../../automation/packet-evidence/README.md) | [packet_reader.py](../../automation/packet-evidence/packet_reader.py) | See component guide; no standalone file in this index |
| [range-exercises](../../automation/range-exercises/README.md) | [academy.py](../../automation/range-exercises/academy.py) · [exercise_api.py](../../automation/range-exercises/exercise_api.py) · [retention.py](../../automation/range-exercises/retention.py) | [test_academy.py](../../automation/range-exercises/test_academy.py) · [test_retention.py](../../automation/range-exercises/test_retention.py) |
| [scanner-environments](../../automation/scanner-environments/README.md) | [core.py](../../automation/scanner-environments/core.py) · [header-cleanup.patch](../../automation/scanner-environments/header-cleanup.patch) · [tools_api.py](../../automation/scanner-environments/tools_api.py) | [test_core.py](../../automation/scanner-environments/test_core.py) · [test_nse.py](../../automation/scanner-environments/test_nse.py) |
| [phoenix-bandwidth-activity](../../implementations/phoenix-bandwidth-activity/README.md) | [activity.py](../../implementations/phoenix-bandwidth-activity/activity.py) · [deploy.py](../../implementations/phoenix-bandwidth-activity/deploy.py) · [probe.py](../../implementations/phoenix-bandwidth-activity/probe.py) | [test_activity.py](../../implementations/phoenix-bandwidth-activity/test_activity.py) |
| [seerr-navigation-recovery](../../implementations/seerr-navigation-recovery/README.md) | [repair.py](../../implementations/seerr-navigation-recovery/repair.py) · [test-worker.js](../../implementations/seerr-navigation-recovery/test-worker.js) | See component guide; no standalone file in this index |

## Recovered deployed implementation

| Component | Source | Verification |
|---|---|---|
| [Traffic simulator controller](../../implementations/traffic-simulator-recovered/README.md) | [API](../../implementations/traffic-simulator-recovered/traffic.py), [controller](../../implementations/traffic-simulator-recovered/traffic_monitor.py) | [Deployed hashes and timer metadata](../../implementations/traffic-simulator-recovered/verification.json); syntax checked, no live execution |
| [Phoenix startup recovery](../../implementations/phoenix-startup-recovery/README.md) | Recovered auth/TLS/ACL code and unit references | [Effective configuration](../../implementations/phoenix-startup-recovery/verification.json), [six offline tests](../../implementations/phoenix-startup-recovery/offline-tests.json) |
| [Phoenix access recovery](../../implementations/phoenix-access-recovery/README.md) | Extracted deployed handler, static route literals and offline harness | [Twelve tests](../../implementations/phoenix-access-recovery/offline-tests.json), [documentation audit](../../implementations/phoenix-access-recovery/DOCUMENTATION-AUDIT.md) |

| Component | Source and runbook | Evidence |
|---|---|---|
| [Guarded Plex orphan cleanup](../../implementations/plex-orphan-cleanup/README.md) | Storage-owner worker, Plex inventory, coordinator, broker action and timer | Eight tests, initial live receipt, desktop/mobile screenshots; production age gate still pending |
| [Phoenix browser client](../../implementations/phoenix-client-recovery/README.md) | Native request, freshness and URL helpers | Seventeen offline browser checks |

| Component | Source and runbook | Evidence |
|---|---|---|
| [Phoenix staging broker](../../implementations/phoenix-broker-recovery/README.md) | Deployed client, peer-checked bridge, attribution helper and units | Twelve isolated tests and effective service properties |

| Component | Source and runbook | Evidence |
|---|---|---|
| [Phoenix task records](../../implementations/phoenix-records-recovery/README.md) | Deployed persistence module, schema behavior and recovery prerequisites | Twelve temporary-state tests; no task content exported |

| Component | Source and runbook | Evidence |
|---|---|---|
| [R65 task durability](../../implementations/phoenix-records-hardening/README.md) | Current module and HTTP edit-version boundary | Seventeen tests, live conflict rejection and desktop/mobile acceptance |

| Component | Source and runbook | Evidence |
|---|---|---|
| [Environment, investigations and Range APIs](../../implementations/phoenix-evidence-recovery/README.md) | Four deployed modules, routes and worker/collector dependencies | Sixteen synthetic-state tests and current deployed source match |

| Component | Source and runbook | Evidence |
|---|---|---|
| [Bounded scanner backend](../../implementations/phoenix-scanner-recovery/README.md) | API, catalogue, worker, engines, diagnostics, correlation and maintenance | Fifteen offline checks; current units, schedules, permissions and engine hashes |

| Component | Source and runbook | Evidence |
|---|---|---|
| [R66 scanner interface](../../implementations/phoenix-scanner-ui/README.md) | Actual deployed HTML/JS and evidence dialog | Fourteen offline tests and live desktop/mobile checks; zero operations submitted |

| Component | Source and runbook | Evidence |
|---|---|---|
| [Scanner acquisition provenance](../../implementations/phoenix-scanner-provenance/README.md) | Historical staging source and rebuild boundaries | Live binary hashes match recorded versions; no download or scan performed |

Release references: [R69 host updates](../../implementations/proxmox/hypervisor-updates/README.md), [R68 cluster inventory](../../implementations/phoenix-cluster-inventory/README.md), [R67 autonomous coverage freshness](../../implementations/phoenix-coverage-freshness/README.md), including deployed code/tests and a real panel capture; [DAEMON cluster and independent witness](../runbooks/forge-cluster-quorum.md), including provisioning source, exact commands and bounded acceptance.

Related: [Project home](../../README.md) · [Evidence map](evidence-map.md) · [Rebuild entry point](../IMPLEMENTATION.md)
