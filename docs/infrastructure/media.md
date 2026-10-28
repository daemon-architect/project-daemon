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
