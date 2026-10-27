# Hardware, operating systems and guest inventory

[Systems](../infrastructure/README.md) · [Architecture](../showcase/architecture.md#1-the-physical-foundation) · [Connections](../infrastructure/connections.md) · [Status](../CURRENT-STATUS.md)

## Choose the inventory you need

| Scope | Source and interpretation |
|---|---|
| Current installed platforms, schedules and network/storage observations | [27 October native sweep](enterprise-20261027.md), [allowlisted facts](enterprise-20261027.json); both Forge nodes, thirteen Linux registrations and separate appliance checks |
| Physical foundation, both Forge hosts | [Current consolidated architecture](../showcase/architecture.md#1-the-physical-foundation), [Forge-01](../infrastructure/forge-01.md), [Forge-02](../infrastructure/forge-02.md), [Arrakis](../infrastructure/arrakis.md), [Caladan](../infrastructure/caladan.md), [RelayX](../infrastructure/relayx.md), [Cerberus](../infrastructure/cerberus.md) |
| Both Proxmox nodes and guest resources | [25 October two-node inventory](../../implementations/proxmox/rebuild-inventory/README.md), including CPU/memory, disks, boot order, storage/node scope, bridges and actual active bond members |
| Guest OS and resource table | [Readable guest table](../../implementations/proxmox/rebuild-inventory/GUESTS.md); offline OS remains MISSING, configured ostype is not proof |
| Later node usage | [Runtime-check outcome](../../assessments/full-infrastructure-restart/README.md); supersedes initial empty Forge-02 assumption |
| Platform/kernel observations | [15-system collection](../../implementations/privilege-module-audit/enterprise-platforms.json), [media delta](../../implementations/media-kernel-remediation/platform-delta.json), [Forge host updates](../../implementations/proxmox/hypervisor-updates/README.md) |

Counts and versions are dated to collection, not live status. The earlier four-system snapshot below remains evidence; it is no longer the complete inventory entry point.

## Historical core snapshot — 19 October 2026


Read-only observations collected on 19 October 2026 through existing authorized management access. This is a four-system checkpoint, not the complete enterprise inventory or proof of rebuild acceptance. See [raw allowlisted evidence](core-platforms.json) and [collector source](collect_core_platform.py).

| System | Platform | CPU topology | Hardware identity |
|---|---|---|---|
| Forge | Proxmox VE manager 9.2.21; Debian 13 | 2 × Xeon E5-2690 v4; 28 cores / 56 threads | Dell PowerEdge R630 |
| Arrakis | TrueNAS 25.10.7; Debian 12 base | 2 × Xeon E5-2698 v3; 32 cores / 64 threads | Dell PowerEdge R730xd |
| Caladan | TrueNAS 25.10.7; Debian 12 base | 2 × Xeon E5-2630; 12 cores / 24 threads | System manufacturer/model absent in DMI; not inferred from board identifier |
| CTRL | Debian 13 virtual machine | 4 guest-visible vCPUs | QEMU Q35 guest; host CPU model is exposed to guest |

The JSON records exact kernel versions and OS-visible memory bytes. These are not installed DIMM capacity measurements. Guest CPU topology is not a count of dedicated physical cores. Reported versions describe the running installation; they are not a claim of latest release or availability of matching installation media. TrueNAS must be rebuilt as the appliance platform, not as a generic Debian installation with the same base version.

## Collection and purpose

On a supported Linux target with Python 3 and util-linux already installed:

```bash
python3 collect_core_platform.py > core-platform-local.json
```

The collector reads OS release files, DMI product/board fields, procfs memory, CPU topology, kernel release and installed appliance/hypervisor version commands. It does not change configuration, install packages or restart services. It intentionally excludes serial numbers, addresses, hostname and credential files. Review each resulting artifact before export; the field allowlist is not a substitute for review.

Acceptance: inspect the JSON, verify the target independently and retain the collection timestamp. Empty DMI fields and UNAVAILABLE mean missing evidence, not inferred hardware. Missing required Linux tools cause collection failure; do not invent replacement values. No production rollback is required for read-only collection; remove only the generated local report if it is not needed.

## Remaining rebuild inputs

Boot media/provenance, disk and NIC layouts, bonds and switch relationships, firmware versions, guest resource allocations, service placement, deployment order, dependency versions and complete configuration templates remain to be reconciled. No installation or restart was performed for this inventory. Follow the reproducibility issue for completion criteria; an isolated rebuild is still required.


## Current Enterprise platform extension — October 22, 2026

[Allowlisted fifteen-system platform inventory](../../implementations/privilege-module-audit/enterprise-platforms.json) supersedes the earlier four-host snapshot for OS/kernel/visible hardware. [Collector and interpretation](../../implementations/privilege-module-audit/README.md). Full service/resource/dependency mappings and isolated rebuild acceptance remain unfinished.


## Enterprise guest allocation extension — October 23, 2026

[Sixteen selected Enterprise and retained recovery guests](../../implementations/ssh-session-guard/guest-resources.json), including CPU/memory, firmware, boot order, disk storage IDs and virtual NIC bridge/VLAN configuration. [Native collector and interpretation](../../implementations/ssh-session-guard/README.md). Supplements the fifteen-system platform inventory; it does not prove a complete clean-room rebuild or discover stopped-guest operating systems.


## Current media platform delta — October 23, 2026

The earlier platform/resource inventories remain dated snapshots. [Fresh OS/kernel delta](../../implementations/media-kernel-remediation/platform-delta.json) records all three media guests on Rocky Linux 10.2 and running kernel `6.12.0-211.67.1.el10_2.x86_64`. [Current acceptance](../../implementations/media-kernel-remediation/README.md) also records four Debian 13 hosts with the unused Telnet client removed. This does not relabel older hardware/package inventories as newly collected.


## Current cluster guest/resource inventory — October 25

[All guest allocations and installed OS evidence](../../implementations/proxmox/rebuild-inventory/GUESTS.md), [structured dependencies](../../implementations/proxmox/rebuild-inventory/cluster-inventory.json) and [collector/runbook](../../implementations/proxmox/rebuild-inventory/README.md). Eleven running OS versions verified; thirty stopped guest/template versions remain missing in this collection. Native NAS witness and physical appliances are outside this cluster collection.
