# Project DAEMON — Services & Tools

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

## Phoenix

Phoenix shows the network, service status and the records behind those statuses. Operators can inspect dependencies, review security events and submit supported actions through scoped workers. A request and its result are separate records; a stale observation should not appear healthy.

[Phoenix implementation](../infrastructure/phoenix.md) · [Security workbench](security-workbench.md)

## Security monitoring

Argus runs Security Onion for network detections, DNS and connection analysis, and Enterprise endpoint evidence. Wazuh provides host inventory, configuration assessment and alerts. LOG receives centralized logs; MON supplies metrics and dashboards. These paths overlap, but one does not prove that the others are working.

[Security services](../infrastructure/security.md) · [Capture transport](../infrastructure/relayx.md)

## Range and Sandbox

The Range includes Active Directory, Windows workstations, Linux, application, database and file servers, scanners, sensors and BSD guests. Sandbox provides intentionally vulnerable and disposable targets. Templates, baselines and reset procedures support repeatable exercises. Kali has attachments to both networks; their separation must be assessed with that in mind.

[Range inventory and exercises](range.md) · [Architecture and placement](architecture.md)

## Media

Seerr handles requests. Radarr and Sonarr manage catalogues and import decisions; Prowlarr connects indexers. SABnzbd downloads and processes jobs. File checks, storage capacity and import verification sit between acquisition and Plex playback. Each stage can fail independently, so a completed download is not treated as proof that playback works.

[Media pipeline](architecture.md#7-media-is-a-dependency-pipeline-not-one-vm)

## Storage and recovery

Arrakis and Caladan supply shared storage and recovery destinations. Backup retention and isolated restore checks have their own procedures and results. Copies remain on the same site. There is no claim of tested site-loss recovery, redundant switching or uninterrupted power.

[Storage](../infrastructure/storage.md) · [Backup retention](../../implementations/workload-backup-retention/README.md)

## Maintenance

Scheduled checks, guarded updates and bounded recovery reduce routine manual work. Automation must check prerequisites, limit retries and record failures. Full unattended-operation acceptance is still in progress; the lab is not presented as maintenance-free.

[System updates](../infrastructure/system-updates.md) · [Unattended workflows](../../implementations/monitoring/unattended-workflows/README.md)

Related: [Network overview](network-map.md) · [Connections](network-map-reference.md) · [Implementation index](../IMPLEMENTATION.md)
