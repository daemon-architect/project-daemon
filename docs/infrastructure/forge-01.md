# Forge-01

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Forge-01 is the established Proxmox compute host. [Forge-02](forge-02.md) is the second cluster member. The common [Forge guide](forge.md) covers lifecycle, backup and recovery decisions.

## Platform and responsibilities

Dell PowerEdge R630; two Xeon E5-2690 v4; 28 physical cores / 56 threads; about 252 GiB OS-visible memory. The dated inventory reports Proxmox 9.2.21 / Debian 13. [Hardware/OS receipt](../inventory/core-platforms.json).

The 24–25 October collection contains 41 configured guest records and eleven running guests on Forge-01, including Phoenix/CTRL, security services, media, operations and Git. Those are dated node observations, not current cluster totals. Guest records include templates, stopped exercise roles and retained recovery state. [Readable resources and OS inventory](../../implementations/proxmox/rebuild-inventory/GUESTS.md), [complete structured snapshot](../../implementations/proxmox/rebuild-inventory/cluster-inventory.json). A later running Forge-02 guest supersedes its initial empty-host assumption.

## Connections and storage

| Attachment | Implemented path | Consumer / limit |
|---|---|---|
| Production and management | `nic5 → vmbr0`, host management `vmbr0.80`; RelayX SFP+4, 10 Gb | [Actual storage route evidence](../../evidence/2026-10-24-topology/forge-path-evidence.json) |
| Capture | `nic1 → vmbr1`, RelayX capture path | Argus capture; not the ordinary storage route |
| Sandbox | `vmbr2`, VLAN 160, no physical uplink | Host-local segment; same name on Forge-02 is a different segment |
| Shared data | Arrakis NFS and Caladan SMB/CIFS definitions under node scope | [Arrakis](arrakis.md), [Caladan](caladan.md), [connection register](connections.md) |
| Cluster | Corosync to Forge-02 and qdevice/qnetd witness on Arrakis | [Commands and failure conditions](../runbooks/forge-cluster-quorum.md) |

Seven then-running infrastructure guest boot placements were accepted on local storage in E170 to reduce NAS boot dependency. That does not make their application datasets local. `local-lvm` means storage local to this node; an identical storage ID on Forge-02 does not make it shared.

## Scripts, decisions and daily operation

[Archive pruning](../reference/automation.md#workload-backup-pruning) uses native Proxmox inventory and explicit VM groups; it preserves protected/recovery references. [Guarded host updates](../../implementations/proxmox/hypervisor-updates/README.md) have their own coordinator, host worker, recovery gate and result evidence. [Cluster rebuild collection](../../implementations/proxmox/rebuild-inventory/README.md) reads hardware, node-scoped stores and actual guest-agent OS evidence. [Isolated guest acceptance](../../implementations/proxmox/guest-acceptance/README.md) verifies a disposable backup/restore without production NICs.

[Compute decisions](../decisions/README.md#compute-and-quorum) explain local infrastructure boot, a separate witness and disabled automatic HA. [Recovery procedure](forge.md#backup-versus-tested-recovery) explains which applications were tested and what remains unverified.

Read-only host checks:

```sh
pvecm status
pvesm status
qm list
ip -d link show
systemctl is-active pveproxy pvedaemon pve-cluster corosync
```

A quorate cluster, reachable Proxmox web interface and running guest are separate checks. Before disruption, inspect active guest disks, external mounts, backup/replication tasks, witness state and cross-host ownership. Stop if storage scope or recovery ownership is ambiguous.

## Maintenance and recovery

Use the common [Forge maintenance procedure](forge.md#operating-checks-and-recovery-limits) and the [cluster runbook](../runbooks/forge-cluster-quorum.md#recovery-and-stop-conditions). Do not permanently force expected votes to one. Preserve the original guest and backup while verifying an isolated restore. No whole-host loss/partition test or full rebuild is claimed by the published component receipts.

## October 28: backup input coverage and Phoenix R69.4

[Source, exact upgrade/rebuild inputs, native proof, screenshot and rollback](../../implementations/monitoring/hypervisor-config-coverage/README.md). Forge-01's real encrypted archive passes expanded coverage for network includes, shared modules and service drop-ins; five copies remain. Forge-02's controller validator is prepared, while its offline exporter and recovery acceptance remain pending. Phoenix now opens selected dependency evidence in place and retains the reason behind unknown coverage. An actual host restore remains untested.
