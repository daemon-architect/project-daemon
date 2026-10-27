# Arrakis

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Arrakis supplies production storage and hosts the cluster witness. Open [Caladan](caladan.md) for the independent recovery destination, [Forge](forge.md) for consumers, or [RelayX](relayx.md) for the physical path.

[Platform](#platform-and-purpose) · [Connections](#connections-and-consumers) · [Data](#data-and-protection) · [Automation](#scripts-and-schedules) · [Operations](#operating-and-troubleshooting) · [Decisions](../decisions/README.md#storage-and-recovery) · [Evidence](#acceptance-and-rebuild-limits)

## Platform and purpose

| Item | Recorded implementation | Evidence date / source |
|---|---|---|
| Physical host | Dell PowerEdge R730xd, two Xeon E5-2698 v3, 32 physical cores / 64 threads | [Platform inventory](../inventory/core-platforms.json), 19 October; OS-visible memory about 252 GiB |
| Appliance | TrueNAS 25.10.7; Debian base is not a generic installation recipe | [Platform collection](../inventory/README.md) |
| Data pool | `Datastore00`, two six-disk RAIDZ2 data vdevs | [Storage design](storage.md#arrakis) |
| Production role | Shared VM/application data, media and backup datasets; encrypted production hierarchy | [Cutover acceptance](../../assessments/arrakis-encryption-migration/FINAL-CUTOVER.md) |
| Other critical role | Native TrueNAS VM QUORUM01 / guest hostname QUORUM-01 | [Cluster and witness](../runbooks/forge-cluster-quorum.md) |

## Connections and consumers

The documented storage path is `eno1 → vlan80 → RelayX sfp-sfpplus3`, with a 10 Gb NAS observation. Switch port identity has a dated mapping; the collector does not continuously poll RelayX. A link-up `eno3` without an address is not accepted failover. [Connection register](connections.md), [actual collector and UI](../../automation/storage-network/README.md).

Forge-01's inspected NFS stores include VM, ISO and BACKUP. Forge-02's accepted recovery/ISO access is node-scoped and read-only. Inspect each Proxmox storage definition's node scope before relying on it. Services can depend on this NAS even when their operating-system disk is local. Same-VLAN storage traffic stays on RelayX; it need not cross Cerberus.

## Data and protection

The encrypted migration, coordinated production cutover and retirement of eight original trees are completed events. Thirteen production filesystems were checked in the retirement acceptance. The old plaintext trees are not current rollback copies. [Retirement source and outcome](../../implementations/verified-original-retirement/README.md).

Production snapshots follow the recorded thirty-day native policy, with workload-specific exceptions such as the separate backup policy. Native replication delivers recovery copies to Caladan. The verifier compares the expected current snapshot GUID, pool/key/property state and scheduled recovery status; it does not hash every file on each run. Snapshot retention, VM archive count and physical free space are distinct controls. [Retention](../../implementations/rolling-recovery-retention/README.md), [backup counts](../../implementations/workload-backup-retention/README.md), [later retention hardening](../../implementations/storage/retention-hardening/README.md).

Keys and configuration recovery remain protected operational prerequisites. This repository intentionally contains no unlock key or credential. An ONLINE pool does not prove that a scrub completed, a share is available, or application recovery succeeded. Earlier controller restrictions on disk self-tests must be reviewed on this hardware rather than copying Caladan's schedule.

## Quorum and availability

QUORUM-01 provides the third vote for the two Forge members through qnetd. It has its own OS, security enrollment and configuration backup. Its current recorded allocation is 3 GiB RAM with native autostart; original 1 GiB seed files are historical. Arrakis outage can therefore affect both storage and witness hosting. Two surviving Forge nodes can retain quorum without the witness, but quorum cannot keep a VM healthy after its disk disappears. No automatic guest HA is enabled. [Exact cluster procedure and failure conditions](../runbooks/forge-cluster-quorum.md).

## Scripts and schedules

| Workflow | Where it executes / changes | Explanation and source |
|---|---|---|
| Network collector | CTRL reads Arrakis kernel state every 60 seconds; no interface modification | [Network observation walkthrough](../reference/automation.md#storage-network-observation) |
| Native snapshots and replication | TrueNAS owns source snapshots; Caladan's tasks receive the copies | [Rolling recovery](../reference/automation.md#rolling-recovery-verification) |
| Original retirement | Historical, destructive Arrakis worker gated by accepted recovery and consumer checks | [Retirement walkthrough](../reference/automation.md#original-filesystem-retirement) |
| Source backup snapshot retirement | Historical separate worker; preserves matched recovery GUID | [Implementation and irreversible limits](../../implementations/verified-original-retirement/README.md#source-backup-snapshot-cleanup) |
| Archive retention | Proxmox owns archive policy; source snapshots can retain deleted blocks | [Five-copy worker](../reference/automation.md#workload-backup-pruning) |
| General schedules | Native maintenance and external observers retain their own owners | [Operations register](operations.md), [update policy](system-updates.md) |

## Operating and troubleshooting

Use these read-only commands in Arrakis's authorized shell, then correlate with the share and consumer rather than making a destructive repair from pool status alone:

```sh
zpool status -v Datastore00
zfs list -o name,used,avail,refer,mountpoint -r Datastore00
zfs get -r encryption,keystatus,mounted,readonly Datastore00/encrypted
ip -d link show
```

A missing pool, unavailable key, receive-resume token, changed dataset mapping, failed share or failed recovery receipt is a stop condition for deletion/cutover work. Before rebooting Arrakis, inspect active Forge disks and external mounts, running writers, replication, backups and witness state. Preserve logging until dependent guests are safely handled. [Dependency procedure](forge.md#operating-checks-and-recovery-limits), [cutover preflight](../../assessments/arrakis-encryption-migration/CUTOVER-PREFLIGHT.md).

Recovery uses verified encrypted copies and retained configuration/key material. Replacing a dataset, rolling back a snapshot or restoring a native configuration can overwrite later state; use the corresponding accepted procedure and isolated restore first. The completed retirement cannot be undone by re-enabling its worker.

## Acceptance and rebuild limits

[Production recovery](../../assessments/arrakis-encryption-migration/PRODUCTION-RECOVERY.md), [retirement receipt and reclamation](../../implementations/verified-original-retirement/README.md#verified-deployment-outcome), [rolling metadata acceptance](../../implementations/rolling-recovery-retention/README.md) and [cluster acceptance](../runbooks/forge-cluster-quorum.md) test different responsibilities. None is a full bare-metal Arrakis rebuild test. Exact current native task exports, independent recovery material and application-specific acceptance must be present before a rebuild. See [Status](../CURRENT-STATUS.md).
