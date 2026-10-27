# Enterprise inventory — 27 October 2026 UTC

[Inventory index](README.md) · [System handbooks](../infrastructure/README.md) · [Connections](../infrastructure/connections.md) · [Structured observations](enterprise-20261027.json)

This dated collection preceded the later [Seerr application acceptance](../../implementations/seerr-guarded-updates/README.md) and [inference-base repair/shutdown](../../implementations/local-inference-base/README.md). Its running-guest count and unresolved Seerr gate are historical observations, not current application state. This collection reads installed systems rather than reusing configured guest OS labels. It supersedes earlier snapshots for the facts below. Earlier evidence remains dated; no cold-boot, rebuild or whole-network security acceptance is implied.

## Installed Linux systems

| Role | Installed OS | Running kernel | Logical CPUs | OS-visible GiB |
|---|---|---|---:|---:|
| CTRL-01 | Debian GNU/Linux 13 (trixie) | `6.12.113+deb13-amd64` | 4 | 7.7 |
| FORGE-01 | Debian GNU/Linux 13 (trixie) | `7.0.14-22-pve` | 56 | 251.77 |
| FORGE-02 | Debian GNU/Linux 13 (trixie) | `7.0.14-25-pve` | 48 | 188.78 |
| MON | Debian GNU/Linux 13 (trixie) | `6.12.113+deb13-amd64` | 2 | 3.76 |
| LOG | Debian GNU/Linux 13 (trixie) | `6.12.113+deb13-amd64` | 2 | 1.86 |
| ISSUING-CA | Debian GNU/Linux 13 (trixie) | `6.12.113+deb13-amd64` | 2 | 1.86 |
| ARGUS-01 | Oracle Linux Server 9.8 | `6.12.0-207.111.5.5.el9uek.x86_64` | 16 | 60.99 |
| WAZUH | Rocky Linux 9.8 (Blue Onyx) | `5.14.0-687.54.1.el9_8.x86_64` | 4 | 7.5 |
| PLEX-01 | Rocky Linux 10.2 (Red Quartz) | `6.12.0-211.67.1.el10_2.x86_64` | 16 | 15.29 |
| MEDIA-OPS-01 | Rocky Linux 10.2 (Red Quartz) | `6.12.0-211.67.1.el10_2.x86_64` | 4 | 7.43 |
| MEDIA-DOWNLOAD-01 | Rocky Linux 10.2 (Red Quartz) | `6.12.0-211.67.1.el10_2.x86_64` | 4 | 7.43 |
| DAEMON-OPS-01 | Debian GNU/Linux 13 (trixie) | `6.12.113+deb13-cloud-amd64` | 2 | 3.83 |
| DAEMON-GIT-01 | Debian GNU/Linux 13 (trixie) | `6.12.113+deb13-cloud-amd64` | 4 | 7.7 |

Both Forge nodes report Proxmox manager 9.2.21. They return the same 42 cluster guest/template records: eleven running on Forge-01 and one on Forge-02. The additional guest is DAEMON-LLM-01, whose commissioning was incomplete at inventory collection. “Running” is a hypervisor process state, not proof of a booted OS, inference service, security enrollment or working application. The Arrakis-hosted quorum witness is outside this Proxmox guest count.

## Storage and switching

Arrakis and Caladan both report TrueNAS 25.10.7 and ONLINE, healthy data pools. Arrakis uses eno1 → vlan80 at 10 Gb; eno3 also has 1 Gb carrier. That carrier observation alone does not establish a tested failover configuration. Caladan reports bond0 with all four 1 Gb ports and VLAN 80 above the LACP bond. The 4 Gb aggregate is shared across flows; it is not a 4 Gb single-flow guarantee.

RelayX reports RouterOS 7.24.2 stable, configured four-member Caladan and two-member Forge-02 LACP bonds, both running. Cerberus reports OPNsense 26.7.6_3 with Unbound, DHCP, syslog-ng and Monit processes present. Process presence is separate from end-to-end delivery. No firewall or switch firmware was upgraded during collection.

Arrakis has a monthly scrub with threshold 20 days; Caladan a weekly Sunday scrub with threshold 7 days. These observations establish configured schedules, not a completed scrub or clean SMART history. Arrakis also reports an optional pool-feature warning. Do not run a pool feature upgrade merely to clear it: compatibility and recovery requirements must be assessed first.

## Monitoring and security findings

The Linux observer now checks enabled schedules dynamically: 245 timers on thirteen registered hosts. Four findings remain: three media integrity reviews and a rejected Seerr update candidate. The source-to-UI acceptance is in [automatic schedule discovery](../../implementations/monitoring/unattended-workflows/SCHEDULE-DISCOVERY.md).

Fresh coverage collectors do not prove a vulnerability-free network. The latest package assessment still contains high/critical matches. The media hosts have kernel 211.68.1 installed but were still running 211.67.1 in this collection; installation is not activation, and retained older kernels remain in installed-package scans. A compatible, audited Seerr candidate still needs full build and runtime acceptance. Argus sustained capture-loss warnings remain active. NAS quota warnings concern the download dataset and its recovery copy; healthy pool-wide capacity does not resolve a dataset quota.

## Repeat the collection

Use the existing [platform collector](collect_core_platform.py) for hardware/OS facts, [two-node inventory collector](../../implementations/proxmox/rebuild-inventory/README.md) for guest and storage relationships, and [observer probe](../../implementations/monitoring/unattended-workflows/automation_probe.py) for systemd acceptance. The native NAS methods used here are `system.version`, `pool.query`, `interface.query`, `service.query` and `pool.scrub.query`; select fields as in the accompanying JSON before export. RouterOS observations use `/system resource` and `/interface bonding`. Never export the raw output of broad configuration or certificate queries.

Read-only collection has no production rollback. Discard only its generated local report when no longer needed. Stop on inaccessible hosts, contradictory node inventories, malformed middleware responses or unverified identity; record missing evidence explicitly. No installation, power action or remediation is hidden inside this inventory snapshot.
