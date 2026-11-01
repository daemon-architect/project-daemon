# Scheduled operations, maintenance and bounded recovery

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

The environment is intended to run its routine checks without an interactive assistant. Native services, timers, schedulers and bounded workers perform the work. A documented schedule is a dated deployment record; an operator should still inspect the timer and its latest result before relying on it.

For OS and application patching, see the [system-update register](system-updates.md): eligibility, schedules, release checks, rollback and pending activation.


[System handbooks](../infrastructure/README.md) · [Connection register](../infrastructure/connections.md) · [Script walkthroughs](../reference/automation.md) · [Decisions](../decisions/README.md)

## Automation register

| Owner | Job / purpose | Recorded cadence | Gates, outcome and scope |
|---|---|---|---|
| RelayX | `daemon-relayx-health` | Every five minutes | Link/counter/resource observations; in-memory baseline resets on boot; Observer v2 discovers configured Ethernet bond members; read the current configured-member receipts rather than treating provisioning-era port counts as live topology; [source, units and runbook](../../implementations/relayx-health/README.md) |
| CTRL | `daemon-defense-health.timer` | Every five minutes; canary once per hour | Indexed canary correlation, switch receipt freshness and sensor capture-drop deltas |
| Enterprise Linux endpoints | `daemon-coverage-guard.timer` | Five minutes, up to sixty seconds jitter | Identity-bound Wazuh checks; limited repairs; thirty-minute cooldown; maximum three daily attempts; maintenance holds |
| CTRL | `daemon-enterprise-vulnerability-monitor.timer` | Daily 05:15, up to fifteen minutes jitter | Fresh scanner database, valid package enumeration, bounded sequential assessment and thirty-day results retention |
| Forge | `daemon-enterprise-restore.timer` and `daemon-enterprise-restore-guard.timer` | Rotation eligibility at 00:15 Eastern daily; independent expiry guard every minute | Four-profile weekly rotation, resource/task admission, NIC-free acceptance and ownership-checked cleanup; [observer contract and rollback](../../implementations/restore-schedule-contract/README.md) |
| Caladan | Disk health and maintenance | Provisioning: health every fifteen minutes; weekly short tests; monthly extended tests; weekly scrub policy | Native task state and actual drive/controller support must be checked; provisioning schedule is historical |
| Caladan | Dataset snapshots | Provisioned hourly/daily/weekly/monthly tiers; later workload-specific retention | Media, backups and expiring archives have distinct policies; snapshots can retain logically deleted data |
| Caladan / migration | Transfer safety guard | Every minute | Pool, capacity and transfer safety; dashboard failures; does not authorize cutover |
| Caladan / migration | Completion verifier | Every five minutes | Snapshot identity/properties and transfer state; separate content/recovery acceptance remains required |
| Cerberus | Approved website-address refresh | Every minute | Exact hostname allowlist, public-address validation, entry expiry and bounded table size |
| Service owners | Certificate renewal and validation | Service-specific native timers | Protected keys, intended issuer/name, reload and consumer validation; no universal renewal interval claimed |
| Enterprise hosts | Controlled package updates | Role-specific daily/guarded policy | Separate from vulnerability assessment and reboot activation; Cerberus and RelayX excluded |

## Examples of useful read-only checks

Run these on the named host through established management access; they are not instructions to restart services or trigger a restore.

```bash
# Eligible Enterprise Linux endpoint
systemctl status daemon-coverage-guard.timer

# CTRL
systemctl status daemon-enterprise-vulnerability-monitor.timer
systemctl status daemon-defense-health.timer

# Forge
systemctl status daemon-enterprise-restore.timer
systemctl status daemon-enterprise-restore-guard.timer
```

For appliance maintenance, inspect native TrueNAS/OPNsense/RouterOS task state and last outcomes rather than installing parallel cron jobs. A timer being enabled is only one part of acceptance: the last run, result freshness, source coverage and failure reporting also matter.

## Failures and notifications

Coverage and vulnerability incidents use stable identities through the existing local Alertmanager path. Persistent conditions wait before notifying; recoveries resolve. Phoenix includes source freshness and reasons. Email remains deferred, so dashboard reporting must not be described as a message delivered to an absent operator.

Automatic repair is intentionally narrower than diagnosis. Invalid configuration, exhausted retries, uncertain identity, missing mounts or unresolved prior cleanup require a visible stop or hold. Security findings are not suppressed merely to reduce a dashboard count.

## Maintenance order

1. Identify dependencies and active work, including replication, backup, application writers and certificate consumers.
2. Establish recovery prerequisites and verify usable checkpoints without exposing secrets.
3. Put only the affected automatic jobs into a documented maintenance state.
4. Make the scoped change with a rollback plan appropriate to the target.
5. Validate the actual service path, its consumers, logs and failure handling.
6. Resume the intended schedules and confirm fresh results.

A NAS shutdown can affect guest data even if guest boot disks are local. A host shutdown can remove monitoring needed to supervise storage. The historical migration maintenance hold has been released after accepted cutover/recovery; migration is complete. Current per-system recovery and idle gates remain. The documentation update itself changes no production schedule. [Current status](../CURRENT-STATUS.md).

## Direct sources

- [Coverage and package-assessment implementation](../../automation/enterprise-security-assurance/README.md)
- [Transfer guard](../../assessments/arrakis-encryption-migration/backup_guard.py) and [completion verifier](../../assessments/arrakis-encryption-migration/completion_verifier.py)
- [Migration acceptance and cutover](../../assessments/arrakis-encryption-migration/CUTOVER-PREFLIGHT.md)
- [Guarded provider activation and recovery](../../automation/proton-activation/README.md)
- [Published recovery evidence](../../evidence/recovery-and-media-20261015.json)

## Current storage and update collectors

[Storage network observations](../../automation/storage-network/README.md) refresh each minute and lose current status after three minutes. [Update readiness](../../automation/internet-update-readiness/README.md) refreshes every fifteen minutes and issues expiring host-bound permits. These jobs report failures and maintenance holds rather than turning missing evidence green.

Related: [Infrastructure index](README.md) · [Security services](security.md) · [Storage](storage.md)

## Keep observation running during maintenance

Use the [collector autonomy runbook](../../implementations/monitoring/collector-autonomy/README.md) for the current registry, producer deadlines, guardian supervision, independent MON checks, update readiness and rollback. Do not re-enable obsolete dated recovery writers or erase real integrity findings. The existing watchdog/exporter are reused; no new VM or listener is needed.

## Restore observer contract — 1 November 2026

The retired monthly timer is intentionally disabled. The separate controller registry must require the current rotation and independent guard instead; [bounded reconciliation and acceptance](../../implementations/restore-schedule-contract/README.md) preserve every other requirement and keep integrity findings distinct from workflow failures. No native restore schedule, executor or baseline is changed.
