# Connections and dependencies

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Each row links the two ends of a documented relationship. **Physical** identifies a cable or bundle; **logical** identifies traffic or a service dependency. VLAN membership is not permission to communicate. Measurements retain their dates in the linked evidence.

| Connection | Path, protocol or trust boundary | What depends on it | Evidence and next page |
|---|---|---|---|
| [Cerberus](cerberus.md) ↔ [RelayX](relayx.md) | Recorded `igb1 ↔ ether1`, tagged VLAN trunk | Routed access, DNS/DHCP/VPN consumers | [Router/switch observation, 26 October](../../evidence/network-map-20261026.json); cable mapping has an older provenance |
| [RelayX](relayx.md) ↔ [Forge-01](forge-01.md) | `sfp-sfpplus4 ↔ nic5 → vmbr0 → vmbr0.80`, 10 Gb, management VLAN 80 | Host management and inspected NAS routes; guest VLAN transport is separate | [24 October path receipt](../../evidence/2026-10-24-topology/forge-path-evidence.json) |
| [RelayX](relayx.md) ↔ [Forge-02](forge-02.md) | `ether42/eno1`, `ether41/eno2`; two active 1 Gb LACP members, `bond0 → vmbr0 → vmbr0.80` | Host management, quorum and accepted management-VLAN guest use | [Installation and member-failure checks](../runbooks/forge-02-proxmox-installation.md); [26 October VLAN evidence](../../evidence/network-map-20261026.json) |
| [RelayX](relayx.md) ↔ [Arrakis](arrakis.md) | Recorded `sfp-sfpplus3 ↔ eno1 → vlan80`, 10 Gb | Production NFS/SMB and witness hosting | [24 October NAS receipt](../../evidence/2026-10-24-topology/nas-evidence.json); switch mapping and NAS observation have different dates |
| [RelayX](relayx.md) ↔ [Caladan](caladan.md) | `ether35/eno4`, `ether36/eno1`, `ether39/eno3`, `ether40/eno2`; four 1 Gb LACP members | Recovery copies, shares and dataset consumers | [Network implementation](../../automation/storage-network/README.md); [26 October switch evidence](../../evidence/network-map-20261026.json) |
| [Forge-01](forge-01.md) ↔ [Arrakis](arrakis.md) / [Caladan](caladan.md) | NFS and CIFS/SMB on the same VLAN 80; RelayX switches the data locally | Guest disks, backups, ISO and baseline stores under their node scope | [Storage routes](../../evidence/2026-10-24-topology/storage-routes.json); [storage guide](storage.md) |
| [Forge-02](forge-02.md) → [Arrakis](arrakis.md) | Accepted node-scoped read-only ISO/recovery NFS mounts | Recovery input, not an automatically writable VM datastore | [Cluster procedure](../runbooks/forge-cluster-quorum.md) |
| [Forge-01](forge-01.md) ↔ [Forge-02](forge-02.md) → [QUORUM-01 on Arrakis](arrakis.md#quorum-and-availability) | Corosync membership; qdevice/qnetd TLS witness | Two-node cluster voting; does not supply guest disks | [Cluster commands and acceptance](../runbooks/forge-cluster-quorum.md) |
| [Arrakis](arrakis.md) → [Caladan](caladan.md) | Native ZFS replication, current source/destination snapshot GUID comparison | Encrypted recovery acceptance and coordinated snapshot expiry | [Rolling verifier](../../implementations/rolling-recovery-retention/README.md) |
| TAP → [RelayX](relayx.md) → [Forge-01](forge-01.md) → [Argus](security.md#argus--security-onion) | TAP input ether46; capture destination SFP+1; host `nic1/vmbr1` | Passive network detections and packet evidence | [Capture path and loss limits](relayx.md#switch-telemetry-and-the-detection-path) |
| [Enterprise sources](security.md) → LOG → Argus | Source-attributed authenticated logging; appliance delivery checked separately | Searchable host/appliance evidence | [End-to-end delivery](../../implementations/enterprise-delivery-proof/README.md) |
| [Enterprise endpoints](security.md) → Wazuh / Fleet | Independent endpoint enrollment, identity and indexing paths | Host inventory, configuration assessment and events | [Coverage guide](security.md), [coverage freshness](../../implementations/phoenix-coverage-freshness/README.md) |
| [Phoenix](phoenix.md) → target platforms | Read collectors and separately authorized mutation brokers | UI evidence and permitted operations | [Execution boundary](../reference/automation.md#how-to-read-an-automation-entry) |
| [Range / Sandbox](../showcase/range.md) → local virtual bridges | Range VLAN 60; host-local Sandbox VLAN 160; Kali has both attachments | Exercises, baselines and lab monitoring | [Full Range](../showcase/range.md); equal bridge names on two hosts do not connect their Sandbox segments |
| [Media services](media.md) → [Cerberus provider policy](cerberus.md) → Internet | Acquisition requires a permitted Proton path; general fallback is a separate decision | Downloader privacy and safe profile switching | [VPN transaction](../reference/automation.md#proton-profile-switching) |

## Native switch evidence follows the member paths

[RelayX observer v2](../../implementations/relayx-health/README.md) discovers configured Ethernet bond members and reports version/count/membership through the existing LOG → Argus → CTRL → Phoenix path. Accepted current scope is fourteen ports with Caladan 4/4 and Forge-02 2/2 reported. This is source-attributed Ethernet evidence, not a claim of end-to-end storage or LACP distributing acceptance.

## Follow an incident through the connections

If Caladan is unreachable, first distinguish management loss, bond degradation, pool/key availability and a failed share. Check the [Caladan procedure](caladan.md#operating-and-troubleshooting) and the [RelayX member paths](relayx.md#port-and-consumer-index); then inspect the exact Forge storage consumer. A healthy switch carrier does not prove an unlocked dataset or a writable share. A successful host management request does not prove application recovery.

If Phoenix reports stale security coverage, follow [the collector watchdog](../reference/automation.md#coverage-freshness), its source receipt and then the [delivery checks](security.md#detection-path-proof). Refreshing a collector cannot repair a missing endpoint registration by itself.

## Evidence still required

A complete source/destination/port rule matrix, every legacy VLAN role, Wi-Fi AP cable identity and every cross-host guest-placement path are not established by the current map. They remain explicit acceptance work in [Status](../CURRENT-STATUS.md). Never infer a firewall allow rule from a line on a diagram.
