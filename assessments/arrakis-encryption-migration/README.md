# Arrakis encryption migration: recovery preparation

2026-10-18. Operator authorized beginning the staged migration while preserving Caladan's existing RAIDZ3 recovery destination, then emphasized the high consequence of any failure. No zero-risk guarantee is possible. This record describes completed preparation, not a completed encryption migration.

## Verified progress

- The previously escrowed Caladan encryption key was supplied in memory over pinned SSH to TrueNAS's native `pool.dataset.encryption_summary` API. `valid_key=true` for the current `caladan` encryption root; the pool remained unlocked, and its managed key is present in the database. No lock/unlock, key rotation, secret arguments or secret output were used. The earlier escrow decryption and encrypted Forge replica checks remain recorded in the readiness assessment.
- Requested and completed a fresh run of the existing encrypted Arrakis configuration-backup service. Its receipt verifies archive integrity, decryption round-trip and secret-seed inclusion, with no retained plaintext. This remains a configuration backup, not full data recovery proof.
- Created `caladan/enterprise/arrakis-recovery` using the native TrueNAS dataset API. It inherits AES encryption, is unlocked, read-only and unshared, and has an 18 TiB quota. The quota limits usage; it does not reserve physical storage. No data has been copied into it. The parent retains its existing Enterprise quota.
- Read Forge storage configuration, disk attachment fields and NAS mounts without collecting VM notes or credentials. At inspection, running guests' Arrakis VM references were unused disk entries; active Arrakis-backed VM disks belonged to stopped guests/templates. Plex playback and importer mounts actively depend on Arrakis SMB. Backups, ISO and VM storage retain NFS paths. This inventory is not proof that all other clients or writers are absent.
- Dry-run recursive compressed ZFS sends from the existing 2026-10-18 midnight snapshots succeeded for BACKUP, DATA, HOME, ISO, MEDIA, TIME_MACHINE_X, VM and daemon-logs. Combined estimated stream size: 14,291,655,413,008 bytes, approximately 13.0 TiB. This fits the provisional 18 TiB cap with room for growth, but stream size is not an exact destination allocation guarantee. No source snapshot was created, no data sent, and no snapshots held or deleted.

## Recovery dependency — verified through isolated restore

Forge's October 15 CTRL VM523 backup was restored into disposable VM994 on local storage. Before boot, network interfaces and host passthrough were removed and verified absent. The restored guest booted and its recovered recipient private key successfully decrypted the current Caladan escrow copy on Forge. No secret material was output. The temporary VM was shut down and destroyed after verification. Production CTRL remained running.

This proves this backup contains a usable decryption key and that the observed escrow can be recovered without the running controller. It is not a full Phoenix application-restore test or an offline backup. Loss of both Forge and the controller still requires another surviving recovery copy. No new plaintext recipient-key copy was placed on Forge solely to claim redundancy.

## Next gates before bulk copy

1. COMPLETED: independent controller/decryption-key recovery was verified using an isolated backup restore, with no production network attachment.
2. Rehearse the supported replication path on disposable data, including encryption inheritance, ACL/property preservation, source-snapshot scope and interrupted-transfer behavior. Use least-privilege temporary transfer access, pinned host keys and bounded throughput. Do not guess a production receive command or use forced destructive receive flags.
3. Review existing Caladan recursive snapshot policies and explicitly define migration retention. The new empty dataset currently sits under an existing recursively snapshotted parent; resolve policy before bulk data is introduced. Do not change unrelated retention.
4. Refresh capacity, source snapshot age, pool health and backup evidence immediately before starting. Use a current consistent snapshot for live writers and a controlled final synchronization later.
5. Copy and verify; inspect dataset/snapshot metadata, ACLs and representative content, then perform an isolated restore. Monitor source growth and destination headroom. Stop on health, integrity, key, capacity or transport failures.

Only after these gates pass should production encrypted Arrakis destinations and individual cutovers proceed under the earlier readiness runbook. Keep originals and working services intact until acceptance. Caladan's pool layout has not changed. No production Arrakis data encryption, deletion, service restart, VM power action or share cutover occurred in this phase.

## Evidence

`caladan-key-verification.json`, `config-backup-verification.json`, `destination.json`, `transfer-estimates.json`, `forge-dependencies.json` and `controller-recovery-inventory.json` contain allowlisted non-secret results. `stage_destination.py` and `estimate.py` preserve the actual staging/dry-run implementation. The protected key intake/validation orchestration and credentials are not published. The staging helper fails closed on unexpected destination properties; do not reuse it as a bulk-copy worker.

[TrueNAS native key validation API](https://api.truenas.com/v25.10/api_methods_pool.dataset.encryption_summary.html) documents `valid_key` as the relevant field even when a dataset is already unlocked.

## Continuation: recovery and transfer rehearsal

An isolated controller VM restore was launched from the October 15 backup on Forge, using disposable VM994 and local storage. Restore is bandwidth-limited to 50 MiB/s; start-on-restore is disabled. Before boot, the worker removes network, PCI/USB/virtiofs passthrough, hooks and custom QEMU arguments, asserts local disk sources, disables automatic startup and limits guest resources. It will validate decryption of the current Forge escrow using the recipient key recovered inside the guest. Success requires explicit guest verification and removal of the temporary VM. Consult the final receipt; launching a restore alone is not success.

The first cross-server synthetic rehearsal failed when the read-only staging parent prevented mount-directory creation. Its synthetic source and destination were removed. The corrected rehearsal briefly permits staging-parent directory creation while setting received datasets explicitly read-only, then restores the parent's read-only setting. This passed for a parent and child dataset: checksums, POSIX ownership/mode, user extended attributes, AES encryption inheritance and recursive snapshot preservation. Test datasets, disabled one-shot cron jobs and temporary staging directories were removed. No production files were used. A subsequent synthetic NFSv4 rehearsal also preserved exact ACL entries for parent and child files. Actual production ACLs and application behavior still require verification after copying.

A separate 4 MiB synthetic test intentionally truncated an encrypted receive. ZFS rejected the truncated stream and created a resume token. Sending from that token completed the receive, cleared the token and produced the expected checksum on an encrypted, read-only destination. Both disposable datasets and their temporary encryption key were removed. This tests ZFS receive resumption locally; it does not prove recovery from every cross-host/network failure.

Four existing recursive Enterprise snapshot tasks now exclude only caladan/enterprise/arrakis-recovery in addition to their prior exclusions. Enabled settings and existing dataset retention remain unchanged. Migration snapshots will be controlled explicitly and not automatically expired until their validation/retention policy is satisfied.

Bulk transfer transport, fresh source snapshots, capacity/health rechecks, NFSv4 ACL verification and complete copy validation remain before production cutover. No production transfer task has been activated.

## Continuation result

Recovery, synthetic POSIX/NFSv4 transfer and interrupted encrypted receive tests passed. All test datasets, temporary test keys, one-shot jobs, stream staging directories and the isolated test VM were removed. Caladan staging is encrypted, unshared and read-only, and its pool remained healthy. The initial mount failure is retained as evidence of a rehearsal finding, with the corrected behavior and passing result recorded separately.

Production data transfer has NOT started. The next work is to establish and validate the production transport with bounded credentials and throughput, refresh source snapshots and capacity, then perform a monitored copy and restore verification before any Arrakis dataset cutover. Do not equate the successful low-level synthetic rehearsal with validation of an unconfigured native production replication job.
