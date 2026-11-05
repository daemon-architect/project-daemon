# System and application updates

Current November5 follow-up: [trust-policy evidence and bounded automatic reference recovery](../../implementations/monitoring/trust-and-reference/README.md), with complete native source, exact install/operations/rollback, public-pin schema, dependency order and actual PhoenixR69.17desktop/mobile acceptance. Native Wazuh confidence is now above0.7;12per-host entities are initialized for13configured agents. Original integrity findings and remaining vendor/rebuild/observation gates remain explicit; earlier entries retain their dated context.

Current November 5 follow-up: [native Enterprise Wazuh behaviour models](../../implementations/wazuh-anomaly/README.md), Phoenix R69.16 read-only model evidence and [complete 13-host package coverage](../../implementations/enterprise-package-coverage/README.md). Exact component source, versions, schemas, commands, units, acceptance, permission/training limits and rollback are linked directly. Models remain learning and isolated full-environment acceptance remains in progress.

Current November 4 follow-up: [Wi-Fi identity and operator scan assessment](../../implementations/wireless-assessment/README.md), Phoenix R69.15, and [scoped critical fixes / vendor-held NAS mitigation](../../implementations/maintenance/critical-remediation-20261104/README.md) supersede older dated snapshots for these components. Actual source, prerequisites, commands, tests, failure limits and rollback are linked directly. Full-environment acceptance remains in progress.

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

> **Later activation acceptance:** Both remaining media guests passed coordinated reboot, service, mount and API checks. Phoenix shows zero confirmed pending reboots. Earlier pending-activation and torrent-check statements below are historical; future unattended execution remains separate. [Acceptance and limits](../../implementations/media-activation/README.md).

> **Status reconciled 22 October 2026:** Five core-host and three media-host guarded security executions completed. [Core outcome](../../implementations/controller-update-headroom/README.md), [media acceptance](../../implementations/media-audit-acceptance/README.md). Older rows are dated deployment evidence; they do not indicate an ongoing migration hold. All three media activations cleared; unattended-window acceptance remains open. [Current delivery status](../CURRENT-STATUS.md).

[Project home](../../README.md) · [Operating schedules](operations.md) · [Security assessment](../../automation/enterprise-security-assurance/README.md)

Project DAEMON uses recurring update jobs, supported application updaters and deliberate appliance maintenance. Vulnerability assessment, package installation, application deployment and reboot activation are separate operations. This register describes recorded implementation and acceptance through 21 October 2026, reconciled 22 October; it is not a fresh fleet-wide patch audit.

## What updates, and how

| Systems / software | Update mechanism and scope | Schedule / acceptance |
|---|---|---|
| MON, LOG, Issuing CA, CTRL and Forge | Guarded sequential Enterprise rollout with verified recovery and service checks | Daily 02:45 host time plus up to five minutes jitter. All five completed the 21 October retry; [outcome and source](../../implementations/controller-update-headroom/README.md). No automatic reboot. |
| Plex, Media Ops and Media Download OS | Existing daily safety-gated security-update services, excluding Plex and Wazuh application packages | Three independent recovery copies and three update runs accepted 21 October. Plex activation cleared; Media Ops/Download activation subsequently passed. [Exact worker and checks](../../implementations/media-audit-acceptance/README.md). Future unattended firing remains separate acceptance. |
| Prowlarr, Sonarr and Radarr | Supported built-in stable-branch automatic updates; each service can write only its own installation subtree and existing data paths | Enabled and verified 11 October. Native backups, authenticated API checks and writes as the actual service user passed. No newer application binary was forced during enablement |
| Seerr | Native scheduled updater builds an official stable release in a separate runtime, checks dependencies and malware, backs up data, checks health and restores the previous runtime/data on deployment failure | Daily 03:40 America/New_York, up to twenty minutes jitter, persistent missed-run handling. Recorded worker returned up_to_date; future upgrade/rollback paths were configured, not live-exercised |
| Git workstation | Official publisher package with digest/checksum and malware checks for the documented GitHub CLI fix | CLI 2.46.0-3 to 2.102.0 verified on 18 October; repository access rechecked. This one-time repair does not establish whole-host automatic update coverage |
| Wazuh central services | Coordinated indexer, manager and dashboard upgrade; later inventory connector and audit-delivery repair | 4.14.9 deployment recorded. Subsequent controlled events reached the manager and remote inventories indexed. [Pipeline acceptance](../../implementations/enterprise-security-pipeline/README.md), [manager coverage limits](../../implementations/manager-security-coverage/README.md). Browser upgrade acceptance is not inferred from these checks. |
| Argus / Security Onion | Platform-specific upgrade and compatibility validation; daily package assessment does not authorize a generic OS updater | No blanket automatic platform-upgrade claim; vendor-managed components require their own maintenance evidence |
| Arrakis and Caladan / TrueNAS | Deliberate native appliance maintenance with storage and consumer dependency checks | No unattended major-version upgrade claim. Encryption migration is complete; normal storage and consumer dependency gates still apply |
| Cerberus / OPNsense and RelayX / RouterOS | Explicitly excluded from automatic OS/firmware updates | Deliberate maintenance preserves management access and uses appliance-specific rollback and acceptance |
| Sandbox and Range | Updated Sandbox software is a separate policy from deliberately vulnerable exercise targets | Do not infer deployed scheduler coverage from policy intent. Metasploitable and Juice Shop are excluded from automatic patching to preserve the intended exercises |

## Application updater engineering

Prowlarr, Sonarr and Radarr retain strict systemd filesystem protection. Only each application's own installation subtree receives the necessary write exception; broad write access to the software directory and root application accounts were not introduced. Native backup and integrity behavior remain part of the supported updater path.

Seerr's coordinator performs network/build work as the restricted service account. A candidate uses the official release source, lockfile, an immutable Node image digest, high/critical production-dependency audit, build/tests and current-definition antivirus scan. Runtime downgrades are rejected. A failed candidate leaves the working build in place.

Deployment briefly pauses the media gate timer and restores it afterward, while the expiring acquisition egress guard remains fail-closed. The configured rollback restores both the old runtime and its consistent data backup; reverting binaries alone can leave an incompatible application database.

These details come from private implementation record E221. The raw deployment configuration is not published. The source-publication gap is explicit; successful no-update execution is not proof of an exercised live rollback.

## Assessment, remediation and reboot are different

The daily vulnerability monitor runs at 05:15 controller time with up to fifteen minutes jitter. It requires a fresh scanner database and valid package enumeration. It reports findings and changes; it does not automatically install every available package or suppress an advisory because the service works.

The 18 October media fixes retained existing kernels. Installing a patched kernel does not activate it: running-version checks and an appropriate reboot window remain necessary. Deferred RPC work requires checking active storage consumers. Lower advisory counts are evidence of changed package matches, not proof of complete remediation.

See the [assurance implementation](../../automation/enterprise-security-assurance/README.md) for source, assessment scope, package changes, remaining exposure and the one-time remediation worker. That worker is not the recurring updater.

## Operator verification and recovery

1. Identify the actual update owner, eligible packages/components, timer and latest receipt.
2. Check migration, backup, storage, playback and management dependencies before permitting disruption.
3. Confirm a usable recovery checkpoint and the intended vendor release/channel.
4. Review the updater result, installed and running versions, service health and affected consumers.
5. Reassess relevant findings and retain an explicit pending-reboot or pending-validation state where necessary.

For the recorded Seerr deployment, these read-only checks inspect the scheduler and last run:

```bash
systemctl status daemon-seerr-auto-update.timer
systemctl status daemon-seerr-auto-update.service
```

Its local result is stored at `/var/lib/daemon/seerr-auto-update/current.json`. Review locally; do not publish protected logs or configuration. Inspection of a timer alone does not prove a successful upgrade.

## Evidence gaps

The media OS worker and its permit/recovery dependencies are now published in the linked implementations. Complete unit/configuration coverage, a clean deployment and isolated whole-environment rebuild still require acceptance. Seerr and other application-specific publication gaps remain separate from the verified OS transactions. Current per-host eligibility requires fresh observation. Platform upgrade acceptance and reboot-dependent fixes remain distinct from documented package installation. No update, restart or production configuration change was executed to create this page.

## Plex runtime security-version check — 18 October 2026

The live Plex identity endpoint reported **1.43.4.10903-e5521bd8c**, matching the official public Linux download feed at verification. This is a running-server observation, not an inferred package version from an older receipt. [Plex's September security notice](https://forums.plex.tv/t/important-security-update-for-plex-media-server-v1-43-2-and-earlier/942319/1) identifies 1.43.2 and earlier and directs users to 1.43.3 or newer. The observed server is above that fix threshold. No Plex update or restart was needed for that advisory. This version check is not a compromise investigation or proof that every dependency is vulnerability-free.

## Deployed readiness coordinator and Plex release automation

On 18 October 2026, the [readiness coordinator, permit guards and Plex stable updater](../../automation/internet-update-readiness/README.md) were deployed. Follow that runbook for exact schedules, source, receipts, maintenance release conditions and rollback limits. The deployment-time migration hold and recovery-copy blockers were resolved on 21 October; subsequent core and media security executions passed. Per-host safety gates remain enforced and can hold future work when evidence is stale or unsafe. Native application updaters are not all gated by the new coordinator; appliance firmware remains manual.
