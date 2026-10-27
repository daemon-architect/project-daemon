# Caladan

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Caladan supplies encrypted storage and recovery copies. Its four-link Ethernet bundle, dataset boundaries and verification jobs are separate parts of that responsibility. [Arrakis](arrakis.md) is the production replication source; [RelayX](relayx.md) supplies the physical member ports.

[Platform](#platform-and-layout) · [Connections](#connections-and-throughput) · [Consumers](#datasets-and-consumers) · [Automation](#scripts-and-schedules) · [Operations](#operating-and-troubleshooting) · [Decisions](../decisions/README.md#storage-and-recovery) · [Evidence](#acceptance-and-limits)

## Platform and layout

| Item | Recorded implementation | Meaning |
|---|---|---|
| CPU / memory | Two Xeon E5-2630; 12 physical cores / 24 threads; about 130 GiB OS-visible memory | [19 October observation](../inventory/core-platforms.json); chassis identity was missing in DMI |
| OS | TrueNAS 25.10.7 | Dated installed platform, not a latest-release claim |
| Data pool | Eleven 4 TB data disks, one RAIDZ3 vdev, separate boot device | Three parity columns within that vdev; backups still required |
| Initial usable capacity | Approximately 28.94 TiB | Provisioning observation, not current free space |
| Encryption | Enterprise dataset hierarchy with protected unlock/recovery material | Data availability depends on imported pool, available keys and mounted datasets |

## Connections and throughput

| NAS member | RelayX member | Accepted role |
|---|---|---|
| eno4 | ether35 | 1 Gb LACP collecting/distributing |
| eno1 | ether36 | 1 Gb LACP collecting/distributing |
| eno3 | ether39 | 1 Gb LACP collecting/distributing |
| eno2 | ether40 | 1 Gb LACP collecting/distributing |

The NAS bond and RelayX `bond-caladan` use IEEE 802.3ad, fast LACP and layer3+4 hashing. VLAN 80 carries the documented storage/management path. Four members provide aggregate capacity across suitable concurrent flows; an ordinary single flow generally remains bounded by one member. The old 10 Gb path is excluded from the active design. [Connection record](connections.md), [observations and UI behavior](../../automation/storage-network/README.md).

The four-member observation establishes member participation. It does not establish a live cable-pull acceptance or sustained 4 Gb benchmark. NAS and switch state must be checked separately; stale mapping must not be colored current merely because the NAS replied.

## Datasets and consumers

| Purpose | Policy / consumer | Important dependency |
|---|---|---|
| Forge backup copies | `backup-caladan`; recorded SMB3 encryption acceptance | Node-scoped Proxmox storage, successful backup and retained decryption capability |
| Lab baselines | `lab-baselines-caladan` | Sealed baseline identity and guest restore procedure |
| Media | Recorded 12 TiB quota ceiling | Quota is a limit, not reserved physical capacity; pool headroom and other consumers still matter |
| Operations / archives / files | Separate purpose-based dataset boundaries | Snapshot expiry and archive deletion must be coordinated |
| Arrakis recovery | `caladan/enterprise/arrakis-recovery/production/` | Native receive jobs, source snapshot policy, GUID/property verifier and unlocked pool |

Recorded dataset settings include checksums, LZ4, atime off, deduplication off, standard synchronous semantics and execution disabled on data-oriented datasets. Workload-specific record sizes avoid treating backups, sequential media and small operational files as identical. [Shared storage design](storage.md#caladan).

## Scripts and schedules

| Workflow | What it actually does | Source and rationale |
|---|---|---|
| Rolling verifier | Every five minutes, checks current expected source/destination GUIDs, scheduled jobs, pool/keys/properties and interrupted receives | [Detailed walkthrough](../reference/automation.md#rolling-recovery-verification) |
| Native replication | Eight recovery tasks with SOURCE retention following source snapshot policy | [Native policy and rollback](../../implementations/rolling-recovery-retention/README.md) |
| Disk/pool maintenance | Native schedules for supported self-tests, scrub and health collection | [Dated operations register](operations.md); re-query native configuration before relying on times |
| Recovery-chain checks | Source/dependent-system evidence used as prerequisite for safe updates | [Recovery-chain implementation](../../implementations/update-recovery-chain/README.md) |
| Retention follow-up | Coordinates snapshots, files and verification expectations | [Retention hardening](../../implementations/storage/retention-hardening/README.md) |

The verifier uses the installed TrueNAS/zettarepl libraries and protected existing transport. It does not publish credentials. Its file and cron SHA-256 pin must change together. A native API change after an appliance upgrade can invalidate the implementation; reaccept it rather than interpreting a service exit code as recovery success.

## Operating and troubleshooting

Run these read-only checks through the established administrative shell:

```sh
zpool status -v caladan
zfs list -o name,used,avail,refer,mountpoint -r caladan/enterprise
zfs get -r encryption,keystatus,mounted,readonly caladan/enterprise
cat /proc/net/bonding/bond0
```

Use the actual native bond name if it differs from the recorded `bond0`. Inspect each member, negotiated aggregator, carrier and VLAN parent. On RelayX, inspect the matching bond and four physical members. If the pool is online but storage is unavailable, next check key state, mount state, share service, ACLs and the consumer's exact route/storage scope.

For recovery verification, inspect `/var/run/daemon-arrakis-verification.json` after the native scheduled job. Required metadata acceptance includes `RECOVERY_METADATA_VERIFIED`, `rolling_source_guid_v2`, scheduled PASS and thirteen matched expected filesystems. This remains metadata verification; use isolated restore for content/application recovery. [Commands and expected results](../../implementations/rolling-recovery-retention/README.md#deployment-operations-and-rollback).

Do not change one side of the LACP bundle and assume the other follows. Retain protected NAS and switch checkpoints and coordinate rollback. Do not destroy a dataset because a mount or authentication failure made it look unused.

## Acceptance and limits

Management and Forge storage access passed after the four-member transition. [Shared UI receipt](../../evidence/2026-10-18-shared-storage-browser.json) verifies the combined view and stale behavior; [rolling recovery](../../implementations/rolling-recovery-retention/README.md) verifies a later metadata checkpoint. Scheduled future expiry, sustained failover, full application restore and whole-site resilience are separate requirements. Shares, keys and replica tasks must be reconstructed from protected native configuration as well as these sanitized inputs.

## Native switch-health coverage

The [RelayX observer v2](../../implementations/relayx-health/README.md) now includes the Caladan four-member Ethernet bond in its native five-minute health messages. Dynamic membership, indexed receipts and Phoenix show the current reported/carrier count. This does not replace LACP distributing state, storage or application acceptance. The transition changed observation only; no bond, VLAN, mount, firewall or firmware setting changed.
