# Media services

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Media is a workflow across Plex, Media Operations, Downloads, storage and network policy. Select a stage below to find its implementation and operational responsibility.

| Stage | Owner / dependency | Source, operations and evidence |
|---|---|---|
| Request and approval | Seerr on MEDIA-OPS-01; account/catalog integration | [Navigation recovery](../../implementations/seerr-navigation-recovery/README.md), [accepted guarded updater and exact source](../../implementations/seerr-guarded-updates/README.md) |
| Catalog and indexer orchestration | Radarr, Sonarr and Prowlarr on MEDIA-OPS-01 | [Media architecture](../showcase/architecture.md#7-media-is-a-dependency-pipeline-not-one-vm); complete standalone provisioning remains incomplete |
| Acquisition and staging | SABnzbd on MEDIA-DOWNLOAD-01; provider and disk-capacity gates | [Provider switch sequence](../reference/automation.md#proton-profile-switching), [bounded supervision](../../implementations/monitoring/independent-supervision/README.md) |
| File safety | Completion/type/stability checks, signatures, scan receipts | [Signature update configuration](../../automation/media-signature-updates/README.md) |
| Import and indexing | Destination file plus application import record plus Plex library result | [Service guide](../showcase/network-capabilities.md#media); each stage needs independent evidence |
| Playback | PLEX-01 with shared NAS media | [Resource/OS inventory](../../implementations/proxmox/rebuild-inventory/GUESTS.md), [kernel and reboot acceptance](../../implementations/media-kernel-remediation/README.md) |
| Activity attribution | WAN counter, active downloader/session metadata and provenance | [Bandwidth correlation source and tests](../../implementations/phoenix-bandwidth-activity/README.md) |
| Updates and recovery | Native update owners, fresh recovery prerequisite, isolated verification | [Media recovery](../../implementations/media-update-recovery/README.md), [readiness](../../automation/internet-update-readiness/README.md) |

Requests, completed downloads, accepted imports, indexed items and successful playback are separate states. A download count cannot prove a library item plays; a successful scan does not establish a title match. Media acquisition remains held when its provider safety condition fails, even when ordinary Internet falls back. [Policy decision](../decisions/README.md#routing-and-provider-vpn).

[Arrakis](arrakis.md) and [Caladan](caladan.md) describe quotas, mounts, encryption and retained blocks. The recorded 12 TiB media quota does not describe downloader staging free space. File removal and ZFS physical reclamation must be checked separately.

The repository contains component source and dated checks, not a complete independent media installer. Account credentials, provider configuration and runtime content are excluded. Seerr 3.5.1 build/runtime/native update acceptance passed on October 27; [source, profile, rollback tests, commands and limits](../../implementations/seerr-guarded-updates/README.md) are published. Three media integrity reviews, OS activation and sustained unattended acceptance remain separate in [Status](../CURRENT-STATUS.md).

## October 28: Argus and Plex scheduled-service reliability

[Actual watcher state recovery, complete bounded detection pagination, durable canonical bridge, native control retries, tests and deployment/rollback](../../implementations/monitoring/service-reliability/README.md). Plex's empty tracking file is recovered automatically without touching media or restarting playback. Argus's stranded detector schedule is rearmed, and a 20-event acknowledged sample matches the actual Phoenix journal. Salt master reachability, native configuration acceptance and inspection-container health remain distinct checks; consult the component's dated limits.

## Exact service wiring and native resources — November 4

[Playback](../../implementations/monitoring/media-unit-wiring/roles/plex.md), [requests/automation](../../implementations/monitoring/media-unit-wiring/roles/media-ops.md) and [downloader](../../implementations/monitoring/media-unit-wiring/roles/media-download.md) pages link every captured fragment directly to source, native target, current state and prerequisites. The scope is the reviewed integrity cohort, with 101 site fragments staged/native-matched and six vendor references. Rocky Linux 10.2/kernel 211 was observed on all three; guest-visible capacities are 16 CPUs/15.3 GiB for Plex and 4 CPUs/7.4 GiB for each supporting host. They are observed capacities, not throughput guarantees. The downloader's local acquisition VPN is active; Plex and Media Ops have no matching local tunnel. Existing gate ordering and deliberately disabled service enablement are retained. The corrected Seerr description follows the effective v3.5.1 override without restarting it. Full application/runtime/protected-site reconstruction remains a separate requirement.

## Non-unit policy and current integrity evidence

[Actual shared policy, native package prerequisites, verifier and mapping acceptance](../../implementations/monitoring/media-host-policy/README.md) complement the existing role unit files. Thirty byte matches, three active-configuration equivalents and scoped audit/SELinux/autoload checks pass; five selected current certificate chains and protected key metadata pass without reading keys. The original three findings/baselines remain; historical authorization and missing artifact attribution remain unfinished.
