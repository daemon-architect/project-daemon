# Arrakis encryption migration

Updated 2026-10-18. **The first production recovery copy is running; Arrakis itself has not been encrypted or cut over.** Arrakis remains the active source, and Caladan retains its existing RAIDZ3 layout. Original datasets and production shares remain intact. No zero-risk guarantee is possible.

## Recovery gates already verified

- The existing escrowed Caladan key passes native TrueNAS `encryption_summary` validation (`valid_key=true`). Keys stayed in protected storage or process memory; none were printed or exported here.
- A fresh encrypted Arrakis configuration backup completed with secret-seed inclusion and verified decryption round-trip. This is configuration recovery, not a full data restore.
- Forge's October 15 CTRL backup was restored to isolated disposable VM994 on local storage. Network and host passthrough were removed before boot. The recovered recipient key decrypted the current Caladan escrow. The test VM was shut down and removed. This proves that specific recovery path, not full application recovery or independence from simultaneous loss of Forge and CTRL.
- Synthetic cross-server POSIX and NFSv4 transfers preserved checksums, ownership, mode, extended attributes, recursive snapshots and ACL entries while inheriting destination AES encryption.
- A separate interrupted encrypted receive resumed successfully and matched its checksum. This was a local ZFS interruption test, not every possible network failure.
- The actual native TrueNAS SSH-pull path subsequently copied a 1 MiB synthetic file. The destination inherited encryption, was read-only after completion and matched its checksum. Test datasets and the native test job were removed.

## Production copy now running

TrueNAS task **Arrakis encrypted recovery copy**, task ID **2**, initial job ID **11337**, runs on Caladan independently of the assistant session. This is a manual migration task, without an automatic schedule. Native retries are set to three.

Source datasets: HOME, DATA, ISO, VM, daemon-logs, MEDIA, TIME_MACHINE_X and BACKUP under Datastore00. The task includes recursive children and selects all snapshot names. Actual preservation of retained snapshot history must be checked after completion; job progress counts are not proof of coverage. Legacy iocage and the TrueNAS `.system` dataset are outside this data-copy allowlist and must be assessed separately before any whole-pool retirement. No whole-pool retirement is authorized by this step.

A fresh recursive snapshot was created atomically across these roots: `migration-encryption-20261018T135052Z`. At initiation, 346 selected source snapshots were protected with hold tag `daemon-encryption-migration`. This prevents retention from expiring those snapshots during transfer. Applications were not quiesced: the copy is a ZFS point-in-time recovery copy, not proof of application-consistent database recovery. Final synchronization and application checks remain required.

The destination is `caladan/enterprise/arrakis-recovery/production`. Its parent has an 18 TiB quota, inherits Caladan encryption, remains unshared, and is excluded from four existing recursive snapshot schedules so staging does not acquire unrelated retention. Existing exclusions and schedules were preserved.

The production container is explicitly writable to permit native creation of mount directories; received children use native `readonly=SET`, which applies after replication finishes. An active receive can therefore report readonly OFF. Neither the container nor received data is exposed through a share. Do not claim the active receive is already a finalized read-only backup.

Native transport is encrypted SSH, limited to **30 MiB/s**. Destination retention is NONE and `allow_from_scratch=false`; destination snapshots must not be automatically deleted or overwritten to repair a mismatch. The approximately 13 TiB initial stream will take roughly five days at this cap, potentially longer with overhead and contention. This is an estimate, not a completion promise.

## Capacity and safety checks

Both pools were ONLINE and healthy immediately before activation. The earlier complete recursive stream estimate was 14,291,655,413,008 bytes. A fresh sizing attempt exceeded the controller's 120-second timeout; no copy was launched by that attempt. The prepared snapshots and holds were inspected before continuing, without creating another snapshot set.

The activation gate instead required current Caladan staging availability to exceed **120% of the entire currently allocated Arrakis source pool**. At activation, source allocation was 14,966,633,318,208 bytes and destination availability was 19,791,208,204,800 bytes. These values are observations, not a guarantee of final allocation. The hard staging quota remains in place.

A root-owned, hash-pinned native cron guard runs on Caladan every ten minutes. It checks destination pool health, encryption availability and remaining staging headroom. On an unsafe condition, it aborts only this named migration's running/waiting native replication jobs. It never deletes data, restarts jobs, changes shares or affects other replication tasks. The headroom threshold is 2 TiB. It emits a local syslog error and writes `/var/run/daemon-arrakis-replication-guard.json`. The initial real invocation was healthy and took no action. Four mocked tests verified healthy, low-space, unhealthy-pool and locked-destination behavior, including exclusion of unrelated/completed jobs. No live transfer was interrupted to test the guard.

This guard covers the Caladan destination, not all failure modes. Source growth, source health, service performance and retained snapshot scope still need review. Guard API failures are recorded as `guard_error`; do not treat an unavailable check as healthy. Existing NAS monitoring remains necessary.

## Least-privilege transfer connection

The Arrakis account `arrakis-replication` has only delegated ZFS `send` on the selected roots. It has no TrueNAS administrative role, sudo, SMB authentication or password authentication. Its SSH key is restricted to Caladan's management source and disables forwarding/PTY through OpenSSH `restrict`.

The private SSH key is held in Caladan's native keychain. The Arrakis host key was obtained through existing trusted access and pinned. No private key was copied into this repository. Native dataset listing and the actual synthetic transfer verified authentication and delegated send access. Retire this temporary account, its delegations and its keychain connection after migration acceptance and after confirming no remaining task depends on them.

## Operations and next gates

On daemon-ops, `python3 arrakis-encryption-migration/check_backup.py` reads current state and writes a sanitized local receipt. On Caladan, the task is visible in the native replication interface. To stop this initial job deliberately, first verify its identity with `midclt call core.get_jobs '[["id","=",11337]]'`, then use `midclt call core.job_abort 11337`. Later runs have different job IDs: never abort an ID without checking its task arguments.

After diagnosing a stopped transfer, `midclt call replication.run 2` invokes the same task. Do not enable destructive restart, remove target data, or release source holds simply to clear an error. Inspect partial receives and native resume behavior first. No automatic cutover is configured.

Next required work:

1. Monitor actual transfer progress, both pools, capacity and Plex/service responsiveness; verify native failure alerts are visible to operators.
2. When complete, compare all intended dataset/snapshot coverage, encryption, read-only properties, ACLs and representative content. Verify intermediate snapshot history explicitly.
3. Perform isolated restore/content checks. Reconcile excluded legacy/system data and any other clients or writers.
4. Create and escrow the Arrakis encryption keys through the existing protected recovery process, then verify recovery before production use.
5. Stage encrypted Arrakis datasets, perform controlled final synchronization and dataset-by-dataset cutover with service acceptance checks and rollback retained.
6. Only after acceptance, review source holds, backup retention and temporary access/guard cleanup. Do not destroy original plaintext datasets merely because replication reports SUCCESS.

## Evidence and implementation

- `replication-connection.json`, `setup_replication.py`: native keychain connection and source send-only identity.
- `native-rehearsal.json`, `native_rehearsal.py`: actual native transfer configuration and verified synthetic result, including cleanup. A read-only parent mount warning was resolved through a controlled temporary parent setting during checksum verification.
- `start_backup.py`, `resume_backup_setup.py`, `production-backup.json`: initial preparation, the timeout recovery path, and real production task activation. `start_backup.py` is a one-shot preparation record, not an unattended rerun command.
- `check_backup.py`, `production-progress.json`: observed progress. Receipts age; consult live state rather than assuming the saved status is current.
- `backup_guard.py`, `install_guard.py`, `test_backup_guard.py`, `backup-guard-installation.json`, `backup-guard-verification.json`: independent destination protection and its verification.
- Existing key, configuration backup, isolated controller restore, POSIX/NFSv4, interrupted receive, capacity and dependency receipts remain in this directory with their original dates and limits.

No production share cutover, source data deletion, Arrakis pool layout change, service restart or NAS reboot was performed for this backup phase.
