# Delivery record and evidence map

> **Historical checkpoint, archived 24 October 2026.** Earlier status statements below are retained as history, not current health or pending work. See the [archive index](README.md) for current replacements.

> **Status reconciled 22 October 2026:** This chronological register preserves historical checkpoints. Use the current delivery index for completed migrations, Phoenix R62, accepted updates and genuinely remaining work. [Current delivery status](../CURRENT-STATUS.md).

[Project home](../../README.md) · [Capabilities](../showcase/capabilities.md) · [Engineering](../showcase/engineering.md)

Curated from the private Project DAEMON enterprise implementation register and verification artifacts. The private register contains more than 270 numbered entries plus later work; it includes iterative fixes, superseded designs and sensitive operational references. It is intentionally not copied wholesale into Git.

**Evidence levels:**
- **Repository evidence:** a screenshot, source or receipt is present here.
- **Recorded acceptance:** the internal dated register describes implementation and checks; original evidence has not yet been fully curated into Git.
- **Partial / pending:** a foundation is deployed but a broader capability remains unfinished.

The table groups engineering work into coherent outcomes rather than counting every edit as a new feature.

| Capability delivered | Register provenance | Evidence/status |
|---|---|---|
| Restored operator SSH and console access; console launch and gesture repairs | E03–E05 | Recorded acceptance; historical repairs |
| Stable menus, scroll reset, collapsible navigation and intuitive environment labels | E06–E13; 15 Oct navigation update | Recorded acceptance; later UI supersedes early layouts |
| Interactive network overview and actual machine-name navigation | E09–E12, E62, E66 | Repository screenshots show current Atlas |
| Sandbox boundaries and Lab/DMZ separation | E16–E18, E28 | Recorded acceptance; not a current exhaustive firewall audit |
| OpenBSD and FreeBSD service foundations | E21–E22; 15 Oct BSD work | [BSD architecture](../architecture/range-bsd.md), [receipts](../../evidence/bsd-range-phase-one.json) |
| Windows evaluation, domain/DNS and workstation readiness | E23–E25, E61, E68 | Recorded acceptance; historical provisioning |
| Cerberus descriptions, group UI, health and native feature work | E26–E33, E51–E60 | Recorded acceptance; ongoing appliance-specific maintenance |
| Traffic simulator runtime, profiles, schedules, deadlines and protocol expansion | E34–E36 | Recorded acceptance; dedicated walkthrough capture pending |
| Readable DNS, connection and firewall telemetry with source samples | E37–E43, E60 | Recorded acceptance |
| Grafana and monitoring visibility | E47, E57–E58, E87, E92 | Recorded acceptance; freshness is checked separately |
| Enterprise Wazuh deployment and source enrollment | E49–E58, E108 | Recorded acceptance; protected account policy retained |
| Passive TAP delivery and sensor packet-boundary work | E63, E69–E70 | Recorded acceptance; sustained capture loss remains a separate issue |
| Verified Enterprise mutual-TLS logging and renewal | E67 | Nine unique indexed test deliveries; negative identity/plaintext tests recorded |
| Phoenix HTTPS, authenticated operations and audit | E71 | Recorded acceptance; later privilege separation supersedes early implementation |
| Plex service, storage, service access and viewing visibility | E72–E75, E223–E227 | Recorded acceptance; high-quality PS5 playback issue remains open |
| Enterprise update and integrity checks | E76–E80, E87, E96 | Recorded acceptance; policy excludes automatic Cerberus/RelayX upgrades |
| RelayX management hardening and source health | E82, E84, E97, E266 | Recorded acceptance; network switching is not a redundant core pair |
| Arrakis certificate, storage health and management controls | E83 | Recorded acceptance; not a fresh complete storage audit |
| Backup failure detection, copies and isolated restoration | E90, E94, E99, E104 | Recorded acceptance; selected recovery paths tested |
| Legacy investigation, event, experiment and authorization views migrated into Phoenix | E98, E101, E109–E111 | Recorded acceptance; actual interface capture pending |
| Media security checks, import policy and periodic cleanup | E216–E218 | Recorded acceptance; scanner limitations remain explicit |
| Downloader egress protection without repeated service stop/start loops | E219–E220 | Recorded acceptance; runtime failures still require investigation |
| Media software update automation | E221 | Recorded acceptance; no blanket automatic reboot claim |
| Native staging, delivery checks and public IPTV | E222, E243–E244; 15 Oct NHK addition | Recorded source/tuner verification; 16 channels, generic guide blocks |
| Separate Anime library and request routing | E245 | Recorded acceptance; personal media details excluded |
| Dependency model and Operate workspace | E247, E252 | Recorded bounded models, freshness rules and browser tests |
| Exact-flow/DNS investigation context | E248 | Recorded correlation tests; latest UI acceptance receipt added here |
| Isolated MON restore and recurring verification | E249, E251 | Recorded isolated service checks and cleanup; not full HA |
| Operation conflict guards, attribution and completion visibility | E254–E257, E262 | Recorded acceptance |
| Restricted API filesystem, dedicated web identity and broker authorization | E258–E260 | Recorded positive/negative authorization checks |
| Firewall and route attribution for protected-path evidence | E253, E264 | Recorded acceptance with namespace and coverage limits |
| Enterprise detections, DNS controls and sensor-health improvements | E265–E270 | Recorded canary/indexed evidence; capture loss is not resolved |
| Security Onion workbench and Enterprise Fleet visibility in Phoenix | 15 Oct workbench/Fleet records | Recorded deployed; full agent coverage must be checked, not assumed |
| Caladan four-port LACP and corrected storage topology | 15 Oct LACP/Atlas records | [Reviewed screenshot](../screenshots/caladan-storage-paths.png) |
| Dedicated Git workstation and tested isolated restore | 15 Oct Git records | [Restore receipt](../../evidence/git-workstation-restore-2026-10-15.json) |
| FreeBSD ZFS jail and offline service package foundations | 15 Oct Range records | [Jail receipt](../../evidence/range-jail-foundations.json), [package receipt](../../evidence/range-service-packages.json) |
| Enterprise Wazuh filesystem and log-ingestion recovery | 15 Oct recovery record | Recorded service/index health and fresh alert ingestion; root cause not proven |
| Checkpointed media-copy repair and verified reclamation | 15 Oct media record | 45-file job completed; 23.47 GB reclaimed; backlog not declared empty |
| Automated bounded IOC evidence gathering and case results | 15 Oct IOC records | [Live UI receipt](../../evidence/phoenix-ioc-browser-2026-10-15.json); historical Wazuh search pending |
| Narrow known-client SAB broken-pipe log policy | 15 Oct SAB record | Six unit tests, service/web checks; real matching recurrence not yet verified |

## What this repository does not claim

- A breach-proof network, exhaustive malware clearance, or zero packet loss.
- Twenty simultaneous 4K transcodes, hardware-accelerated Plex, or resolved PS5 high-quality playback.
- Full failover when Forge or multiple physical systems are lost.
- Finished networked FreeBSD application/database exercise workflows.
- Completed participant identity/RBAC provisioning through Phoenix.
- Working email delivery, UPS protection or independent offline disaster recovery.
- A complete sanitized source/configuration export sufficient to rebuild every system today.

## Evidence publication backlog

Expand reviewed screenshots for investigations, Security Onion coverage, operations/audit, recovery, media and Range workflows. Curate implementation modules and tests alongside their documentation. Retain dates and state whether a screenshot is current, historical or superseded. Never substitute a mockup for a genuine capability capture.


## Range curriculum and Proton profile staging

Ten synthetic OWASP-category lifecycles passed live acceptance; fourteen Range regression tests and four location-matching tests accompany this release. Added evidence-backed lab Wazuh correlation, bounded retention, authenticated VPN upload staging and dynamic profile-location matching. See the [implementation record and limits](range-and-vpn.md). Profile activation subsequently passed live acceptance: see [activation](../../automation/proton-activation/README.md). Full learner-network integration and native Wazuh frequency semantics remain incomplete.


## System-update implementation register — 18 October 2026

[System and application updates](../infrastructure/system-updates.md) brings together the recurring Enterprise package rollout, media OS patch evidence, Prowlarr/Sonarr/Radarr native updates, Seerr release-validation workflow, Wazuh component upgrade and deliberate appliance exclusions. Documentation publication is complete; outstanding reboot and acceptance checks remain explicitly pending.


## Cerberus standard dashboard restored — 18 October 2026

Removed the optional custom dashboard and its two user-layout selectors at the owner's request. Native OPNsense dashboard retained; archived and cleared the reviewed command-line PHP error report. Core integrity, PF syntax, fresh management access and the standard route/authentication boundary passed. [Scope, evidence and limitations](../infrastructure/cerberus.md#18-october-2026--custom-dashboard-removed).

## 18 October 2026 — shared storage topology and autonomous update gates

Delivered [one RelayX / Arrakis / Caladan diagram](../../automation/storage-network/README.md), with live NAS observations, four LACP member paths, interface evidence and stale-state checks. Added [scheduled update readiness and Plex stable release checks](../../automation/internet-update-readiness/README.md), expiring permits, recovery gates, local alerting and Phoenix status. Live browser validation passed; actual package upgrade remains untested because Plex was already current. Migration and backup holds are retained.

## Latest accepted delivery — reconciled 22 October 2026

[Current delivery index](../CURRENT-STATUS.md) links completed encryption/retirement, rolling recovery, controller LVM promotion, five-host core and three-host media update execution, audit delivery, identity-control remediation and Phoenix R60–R62. The architecture map is published on the homepage. Configuration remediation, remaining media activation and complete isolated rebuild acceptance remain open.
