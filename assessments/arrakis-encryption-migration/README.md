# Arrakis encryption migration: recovery preparation

2026-10-18. Operator authorized beginning the staged migration while preserving Caladan's existing RAIDZ3 recovery destination, then emphasized the high consequence of any failure. No zero-risk guarantee is possible. This record describes completed preparation, not a completed encryption migration.

## Verified progress

- The previously escrowed Caladan encryption key was supplied in memory over pinned SSH to TrueNAS's native `pool.dataset.encryption_summary` API. `valid_key=true` for the current `caladan` encryption root; the pool remained unlocked, and its managed key is present in the database. No lock/unlock, key rotation, secret arguments or secret output were used. The earlier escrow decryption and encrypted Forge replica checks remain recorded in the readiness assessment.
- Requested and completed a fresh run of the existing encrypted Arrakis configuration-backup service. Its receipt verifies archive integrity, decryption round-trip and secret-seed inclusion, with no retained plaintext. This remains a configuration backup, not full data recovery proof.
- Created `caladan/enterprise/arrakis-recovery` using the native TrueNAS dataset API. It inherits AES encryption, is unlocked, read-only and unshared, and has an 18 TiB quota. The quota limits usage; it does not reserve physical storage. No data has been copied into it. The parent retains its existing Enterprise quota.
- Read Forge storage configuration, disk attachment fields and NAS mounts without collecting VM notes or credentials. At inspection, running guests' Arrakis VM references were unused disk entries; active Arrakis-backed VM disks belonged to stopped guests/templates. Plex playback and importer mounts actively depend on Arrakis SMB. Backups, ISO and VM storage retain NFS paths. This inventory is not proof that all other clients or writers are absent.
- Dry-run recursive compressed ZFS sends from the existing 2026-10-18 midnight snapshots succeeded for BACKUP, DATA, HOME, ISO, MEDIA, TIME_MACHINE_X, VM and daemon-logs. Combined estimated stream size: 14,291,655,413,008 bytes, approximately 13.0 TiB. This fits the provisional 18 TiB cap with room for growth, but stream size is not an exact destination allocation guarantee. No source snapshot was created, no data sent, and no snapshots held or deleted.

## Recovery dependency still requiring proof

Forge has controller VM523 backup archives from October 14 and 15. Existing inspected restore receipts apply to other VMs, not to CTRL. The Forge recovery directory contains Caladan's encrypted key copy but no standalone recipient private key was found there. A recovery method for the decryption private key after loss of CTRL must be verified, for example by isolated restoration of a suitable controller backup. A raw decryption key was not newly copied onto Forge's unencrypted filesystem merely to declare redundancy. Do not describe this gate as passed.

## Next gates before bulk copy

1. Prove independent controller/decryption-key recovery, without attaching an isolated restore to production networking.
2. Rehearse the supported replication path on disposable data, including encryption inheritance, ACL/property preservation, source-snapshot scope and interrupted-transfer behavior. Use least-privilege temporary transfer access, pinned host keys and bounded throughput. Do not guess a production receive command or use forced destructive receive flags.
3. Review existing Caladan recursive snapshot policies and explicitly define migration retention. The new empty dataset currently sits under an existing recursively snapshotted parent; resolve policy before bulk data is introduced. Do not change unrelated retention.
4. Refresh capacity, source snapshot age, pool health and backup evidence immediately before starting. Use a current consistent snapshot for live writers and a controlled final synchronization later.
5. Copy and verify; inspect dataset/snapshot metadata, ACLs and representative content, then perform an isolated restore. Monitor source growth and destination headroom. Stop on health, integrity, key, capacity or transport failures.

Only after these gates pass should production encrypted Arrakis destinations and individual cutovers proceed under the earlier readiness runbook. Keep originals and working services intact until acceptance. Caladan's pool layout has not changed. No production Arrakis data encryption, deletion, service restart, VM power action or share cutover occurred in this phase.

## Evidence

`caladan-key-verification.json`, `config-backup-verification.json`, `destination.json`, `transfer-estimates.json`, `forge-dependencies.json` and `controller-recovery-inventory.json` contain allowlisted non-secret results. `stage_destination.py` and `estimate.py` preserve the actual staging/dry-run implementation. The protected key intake/validation orchestration and credentials are not published. The staging helper fails closed on unexpected destination properties; do not reuse it as a bulk-copy worker.

[TrueNAS native key validation API](https://api.truenas.com/v25.10/api_methods_pool.dataset.encryption_summary.html) documents `valid_key` as the relevant field even when a dataset is already unlocked.
