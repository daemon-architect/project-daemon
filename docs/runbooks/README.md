# Runbooks

[Start here](../README.md) · [Implementation inputs](../IMPLEMENTATION.md) · [Source catalogue](../showcase/component-index.md)

These are direct entry points into checked-in component procedures. Follow each guide's prerequisites, scope and stop conditions. This index is not a claim that a complete clean-site rebuild has passed.

| Task | Procedure / implementation | Acceptance boundary |
|---|---|---|
| Understand the deployment foundation | [Hardware and OS inventory](../inventory/README.md), [architecture](../showcase/architecture.md) | Dated observations; full bootstrap remains incomplete |
| Maintain Enterprise packages | [Update readiness](../../automation/internet-update-readiness/README.md), [update policy](../infrastructure/system-updates.md) | Recovery and idle gates; appliance upgrades remain deliberate |
| Activate updated runtimes | [Runtime maintenance](../../implementations/enterprise-runtime-acceptance/README.md) | Accepted guest/service changes; operations guest dependency remains explicit |
| Check source-log delivery | [Scheduled delivery proof](../../implementations/enterprise-delivery-proof/README.md) | Specific marker identities and freshness, not universal event coverage |
| Investigate correlated evidence | [IOC worker and offline tests](../../automation/investigations/README.md) | Bounded association, no automatic compromise verdict |
| Reconcile software inventory | [Inventory consistency](../../implementations/inventory-consistency/README.md) | Collection, synchronization and indexing are separate |
| Manage backup retention | [Workload retention worker](../../implementations/workload-backup-retention/README.md) | Keep ownership, copy identity and recovery gates |
| Verify a restored guest | [Isolation and restore runbook](../../implementations/enterprise-runtime-acceptance/RESTORE-RUNBOOK.md) | New wrapper acceptance remains separate from older restore receipts |
| Understand encrypted storage recovery | [Production recovery](../../assessments/arrakis-encryption-migration/PRODUCTION-RECOVERY.md) | Follow recorded dependencies; no secret recovery material published |
| Operate Range fixtures | [Exercise runbook](../../automation/range-exercises/README.md) | Synthetic administrator pilot, not full delegated learner access |
| Reproduce BSD foundations | [BSD phase one](bsd-range-phase-one.md), [FreeBSD jails](range-jail-foundations.md) | Historical phase acceptance; networked applications remain unfinished |
| Use bounded scanning | [Environment-scoped scanner](../../automation/scanner-environments/README.md) | Respect accepted target/origin limits |
| Maintain media signatures | [Signature automation](../../automation/media-signature-updates/README.md) | Scanner limits and failure behavior remain explicit |
| Review media OS maintenance | [Kernel remediation](../../implementations/media-kernel-remediation/README.md) | Dated execution and boot acceptance |

Before applying a procedure, inspect its actual source and dated evidence via the [evidence map](../showcase/evidence-map.md). Do not substitute a historical screenshot for current health checks.

[Phoenix startup reconstruction](../../implementations/phoenix-startup-recovery/README.md) now provides actual entry points, dependency/permission requirements, safe inspection commands, offline tests and explicit installation stop conditions.

## Cluster and unattended operation

[Forge-02 installation](forge-02-proxmox-installation.md) · [Cluster and witness](forge-cluster-quorum.md) · [Unattended workflow checks](../../implementations/monitoring/unattended-workflows/README.md) · [Current status](../CURRENT-STATUS.md)
