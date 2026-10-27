# Arrakis and Caladan — storage, integrity and recovery

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

> **Status reconciled 22 October 2026:** Production migration and original retirement are complete; hardware descriptions and measurements below retain their recorded dates. [Current delivery status](../CURRENT-STATUS.md).


## Choose a storage system or process

[Arrakis handbook](arrakis.md) covers production data, encryption, consumers, maintenance and witness hosting. [Caladan handbook](caladan.md) covers the four-member LACP path, encrypted dataset purposes, recovery receiver and verification. Each links configuration, scripts, decisions, operating checks, rollback and dated acceptance.

[Connection register](connections.md) · [Storage decisions](../decisions/README.md#storage-and-recovery) · [Script walkthroughs](../reference/automation.md#storage-network-observation)

## Arrakis

Arrakis provides the original production shared datasets and backup storage. Recorded topology is **two six-disk RAIDZ2 data vdevs** in `Datastore00`. Each vdev has its own parity tolerance; losing a vdev can lose the pool. This is not a mirror layout. The project records a migration from TrueNAS CORE to **TrueNAS 25.10.7**, with subsequent service repair and acceptance. That is a dated platform record, not a claim about the latest vendor release.

The 18 October pool review reports ONLINE and no known data errors, but also records a canceled scrub and supported features not yet enabled. Neither an ONLINE state nor the absence of recorded errors substitutes for a completed scrub or restore. Feature upgrades are not performed merely to remove a warning because they can affect backward compatibility.

Arrakis encrypted production migration is **complete**. Production cutover, scheduled recovery and isolated controller restore were accepted; all eight original trees were subsequently retired through dependency-aware gates. See [retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling recovery](../../implementations/rolling-recovery-retention/README.md).

## Caladan

Caladan was provisioned with **eleven 4 TB data disks in one RAIDZ3 vdev**, separate from its boot device. Initial usable dataset capacity was approximately **28.94 TiB**. This is a provisioning baseline, not current free space. Three parity columns provide redundancy within that vdev; they do not replace backups or protect against deletion, lost keys, fire or an entire-system failure.

The encrypted Enterprise dataset hierarchy separates backups, media, lab baselines, files and operations. Recorded defaults include checksums, LZ4, atime off, deduplication off and standard synchronous-write semantics. Data-oriented datasets disable execution. Record sizes were selected by workload: large sequential backup/media data versus smaller operational files.

| Storage purpose | Recorded policy / integration | Interpretation |
|---|---|---|
| Backup copies | `backup-caladan` integrated with Forge; SMB3 encryption acceptance recorded | Additional copy location, not offsite independence |
| Operational archives | `archives-caladan` with bounded retention and holds | Expiry and snapshot policies must agree or deleted archives still consume space |
| Media capacity | Recorded 12 TiB quota ceiling | A maximum, not preallocated or guaranteed free space |
| Baselines, files and operations | Separate dataset boundaries and purpose-based quotas | Policy isolation without separate physical disks |
| Migration recovery staging | Encrypted destination, capacity guard, retained recovery material | Accepted encrypted recovery; daily verification and coordinated retention continue |

Initial policy reserved roughly twenty percent pool headroom through a parent quota. Later migration staging has its own capacity decisions. Never sum child quota ceilings and call that additional physical capacity.

## Network paths

[![Forge, RelayX, Arrakis and Caladan physical storage paths](../diagrams/storage-paths.svg)](../diagrams/storage-paths.svg)

Forge's physical route is now explicit: `vmbr0.80 → vmbr0 → nic5 → RelayX sfp-sfpplus4`, verified 24 October at 10 Gb/s full duplex. NFS and CIFS stores use the same local VLAN 80 route without a gateway hop. [Complete path and sanitized receipt](../showcase/architecture.md#2-physical-storage-transport). The earlier Caladan-only screenshot remains in the dated gallery.

The 15 October deployment changed Caladan to four-port IEEE 802.3ad LACP, with FAST negotiation and layer3+4 hashing. The four negotiated links are 1 Gb each; aggregate capacity can serve distributed flows while a normal single flow remains limited to a member's speed. The earlier failed 10 Gb path is not the active four-member design.

| RelayX port | Caladan NIC | Recorded link |
|---|---|---|
| ether35 | eno4 | 1 Gb, collecting/distributing |
| ether36 | eno1 | 1 Gb, collecting/distributing |
| ether39 | eno3 | 1 Gb, collecting/distributing |
| ether40 | eno2 | 1 Gb, collecting/distributing |

All members shared an aggregator at acceptance. Fresh management connections and Forge storage access passed. Cable-pull failover and sustained four-gigabit throughput were not established by those checks. Phoenix distinguishes observed link state, aggregate capacity and logical storage dependencies.

## Integrity and lifecycle automation

Caladan's provisioning records describe periodic disk-health collection, short and extended self-tests, scrubs, recursive snapshots and tiered retention. Subsequent policy separated media and backup retention from longer-lived operational data. Exact schedules are time-sensitive: the [operations register](operations.md) labels their evidence date rather than claiming an unchanged current schedule.

Arrakis has recorded disk-health baselines and scheduled maintenance. Earlier hardware/controller constraints affected whether drive self-tests were appropriate. Native middleware and actual controller capabilities must be checked before copying a maintenance recipe between the two NAS systems.

Snapshot retention, archive deletion and filesystem reclamation are different processes. Early migration pruning retained ten successful copies per eligible VM. The later [workload policy](../../implementations/workload-backup-retention/README.md) replaced that with five active Enterprise/production DMZ copies and lower exercise-system counts. Existing snapshots still reference deleted blocks, so logical deletion did not immediately accelerate the snapshot-based transfer or free equivalent physical capacity.

## Encryption migration workflow and implementation

```mermaid
flowchart LR
    S[Original Arrakis datasets and held snapshots] --> R[Encrypted recovery copy on Caladan]
    R --> V[Snapshot identity and property verification]
    V --> C[Content and isolated recovery acceptance]
    C --> L[Capacity-gated local encrypted copy on Arrakis]
    L --> Q[Quiesce writers and reconcile final changes]
    Q --> T[Coordinated share and consumer cutover]
    T --> A[Acceptance with originals retained]
```

The diagram records the completed migration sequence through retained-original acceptance. Original retirement was a later, separately verified step. These are historical safety gates, not outstanding migration work. Recovery material must be recoverable independently of the systems being changed. Native replication, guard processes and verification jobs continue independently of the interactive assistant.

| Question | Direct implementation / evidence |
|---|---|
| What is being migrated and what remains? | [Migration plan and status scope](../../assessments/arrakis-encryption-migration/README.md) |
| Can the destination safely accept more data? | [Guard source](../../assessments/arrakis-encryption-migration/backup_guard.py) · [Guard tests](../../assessments/arrakis-encryption-migration/test_backup_guard.py) |
| Do received snapshots and properties match? | [Completion verifier](../../assessments/arrakis-encryption-migration/completion_verifier.py) · [Coverage receipt](../../assessments/arrakis-encryption-migration/snapshot-coverage-verification.json) |
| Was any file content actually compared? | [ISO content receipt](../../assessments/arrakis-encryption-migration/iso-content-verification.json) · [VM-image receipt](../../assessments/arrakis-encryption-migration/vm-content-verification.json) |
| Was the local encryption approach rehearsed? | [Rehearsal](../../assessments/arrakis-encryption-migration/rehearse_local_encryption.py) · [Result](../../assessments/arrakis-encryption-migration/local-encryption-rehearsal.json) |
| What were the historical cutover gates? | [Cutover preflight](../../assessments/arrakis-encryption-migration/CUTOVER-PREFLIGHT.md) · [Post-prune acceptance](../../assessments/arrakis-encryption-migration/POST-PRUNE-ACCEPTANCE.md) |
| What was retained during pruning? | [Retention policy and limits](../../assessments/arrakis-encryption-migration/BACKUP-RETENTION.md) |

## Recovery constraints

The pool's single boot device, shared physical location, lack of installed UPS protection and primary-compute dependency are recorded availability limits. More backup copies on nearby storage improve recovery options without proving resilience to a common power or site incident. A dataset encryption key is not a backup; an encrypted backup without recoverable keys is not a recovery capability.

## Shared live connection view

Phoenix now shows RelayX, Arrakis and Caladan in one graphical pane, with expandable interface evidence. [Implementation, current paths, source and screenshot](../../automation/storage-network/README.md). Dated switch mappings and live NAS link observations remain distinct.

Related: [Infrastructure index](README.md) · [Forge dependencies](forge.md) · [Evidence register](evidence.md)
