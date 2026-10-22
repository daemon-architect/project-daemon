# Arrakis encryption migration

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

Historical checkpoint, 2026-10-18: **the first recovery copy was running and cutover had not yet occurred. This checkpoint is superseded by completed production acceptance and retirement linked above.** Arrakis remains the active source, and Caladan retains its existing RAIDZ3 layout. Original datasets and production shares remain intact. No zero-risk guarantee is possible.

## Recovery gates already verified

- The existing escrowed Caladan key passes native TrueNAS `encryption_summary` validation (`valid_key=true`). Keys stayed in protected storage or process memory; none were printed or exported here.
- A fresh encrypted Arrakis configuration backup completed with secret-seed inclusion and verified decryption round-trip. This is configuration recovery, not a full data restore.
- Forge's October 15 CTRL backup was restored to isolated disposable VM994 on local storage. Network and host passthrough were removed before boot. The recovered recipient key decrypted the current Caladan escrow. The test VM was shut down and removed. This proves that specific recovery path, not full application recovery or independence from simultaneous loss of Forge and CTRL.
- Synthetic cross-server POSIX and NFSv4 transfers preserved checksums, ownership, mode, extended attributes, recursive snapshots and ACL entries while inheriting destination AES encryption.
- A separate interrupted encrypted receive resumed successfully and matched its checksum. This was a local ZFS interruption test, not every possible network failure.
- The actual native TrueNAS SSH-pull path subsequently copied a 1 MiB synthetic file. The destination inherited encryption, was read-only after completion and matched its checksum. Test datasets and the native test job were removed.

## Production copy now running

Eight native TrueNAS tasks now run independently of the assistant session: task 2 handles BACKUP, and tasks 3–9 handle MEDIA, TIME_MACHINE_X, VM, ISO, daemon-logs, HOME and DATA respectively. Each task has a distinct child destination under production. The existing native concurrency limit is five; additional tasks wait. These are manual migration tasks without recurring schedules, with three native retries. See parallel-result.json for the activation job IDs.

Source datasets: HOME, DATA, ISO, VM, daemon-logs, MEDIA, TIME_MACHINE_X and BACKUP under Datastore00. The task includes recursive children and selects all snapshot names. Actual preservation of retained snapshot history must be checked after completion; job progress counts are not proof of coverage. Legacy iocage and the TrueNAS `.system` dataset are outside this data-copy allowlist and must be assessed separately before any whole-pool retirement. No whole-pool retirement is authorized by this step.

A fresh recursive snapshot was created atomically across these roots: `migration-encryption-20261018T135052Z`. At initiation, 346 selected source snapshots were protected with hold tag `daemon-encryption-migration`. This prevents retention from expiring those snapshots during transfer. Applications were not quiesced: the copy is a ZFS point-in-time recovery copy, not proof of application-consistent database recovery. Final synchronization and application checks remain required.

The destination is `caladan/enterprise/arrakis-recovery/production`. Its parent has an 18 TiB quota, inherits Caladan encryption, remains unshared, and is excluded from four existing recursive snapshot schedules so staging does not acquire unrelated retention. Existing exclusions and schedules were preserved.

The production container is explicitly writable to permit native creation of mount directories; received children use native `readonly=SET`, which applies after replication finishes. An active receive can therefore report readonly OFF. Neither the container nor received data is exposed through a share. Do not claim the active receive is already a finalized read-only backup.

Native transport remains encrypted SSH; the artificial 30 MiB/s cap was removed with operator approval. Destination retention is NONE and `allow_from_scratch=false`. Source data, snapshot holds and partial receives are preserved. Separate dataset streams use Caladan's four-member 1 Gb/s LACP bond. The first 40-second parallel sample measured 2,717.1 Mb/s aggregate ingress across three members, while BACKUP moved at 96.0 MiB/s. A second 40-second sample measured 2,674.5 Mb/s with traffic on all four members; BACKUP averaged 52.2 MiB/s as other streams became active. Shared-member hashing and disk/source contention mean aggregate improvement does not guarantee proportional improvement to the largest task. This includes wire overhead and is not a guaranteed sustained application rate. A single dataset stream remains limited to one member; the large BACKUP history may determine completion time. Full-copy verification and final synchronization are additional work.

## Capacity and safety checks

Both pools were ONLINE and healthy immediately before activation. The earlier complete recursive stream estimate was 14,291,655,413,008 bytes. A fresh sizing attempt exceeded the controller's 120-second timeout; no copy was launched by that attempt. The prepared snapshots and holds were inspected before continuing, without creating another snapshot set.

The activation gate instead required current Caladan staging availability to exceed **120% of the entire currently allocated Arrakis source pool**. At activation, source allocation was 14,966,633,318,208 bytes and destination availability was 19,791,208,204,800 bytes. These values are observations, not a guarantee of final allocation. The hard staging quota remains in place.

A root-owned, hash-pinned native cron guard runs every minute and covers all eight migration tasks. It checks destination pool health, encryption and a 2 TiB remaining-headroom threshold. Unsafe destination conditions disable these migration tasks and send SIGTERM only to matching resumable ZFS receivers, with PID identity checks; partial data is retained. Native retries can delay final stopping. A failed task generates an alert without stopping healthy sibling tasks. The guard never deletes data, changes shares or automatically restarts tasks.

Important correction: `core.job_abort` cannot abort native replication jobs in this TrueNAS release. Earlier mock tests did not reveal that API limitation. The scoped receiver stop and native resume were exercised during the rate change and dataset split. The current multi-task guard has been observed healthy with all eight tasks represented. Synthetic tests exercise decision logic; they are not a destructive live-failure test.

Phoenix's existing restricted Caladan observer now supplies allowlisted migration state. Failed tasks, stale observations, unsafe destination state, stale guard receipts and apparent stalled progress become incidents and a top-of-overview attention banner. Dashboard-only notification is the operator's chosen channel; it does not send an external push. Task completion does not prove restore acceptance.

This guard covers the Caladan destination, not all failure modes. Source growth, source health, service performance and retained snapshot scope still need review. Guard API failures are recorded as `guard_error`; do not treat an unavailable check as healthy. Existing NAS monitoring remains necessary.

## Least-privilege transfer connection

The Arrakis account `arrakis-replication` has delegated ZFS `send`, `hold` and `release` only on the selected roots. The first real incremental stream exposed a missing hold permission; these narrowly scoped permissions were added before resuming. It has no destroy or rollback delegation. It has no TrueNAS administrative role, sudo, SMB authentication or password authentication. Its SSH key is restricted to Caladan's management source and disables forwarding/PTY through OpenSSH `restrict`.

The private SSH key is held in Caladan's native keychain. The Arrakis host key was obtained through existing trusted access and pinned. No private key was copied into this repository. Native dataset listing and the actual synthetic transfer verified authentication and delegated send access. Retire this temporary account, its delegations and its keychain connection after migration acceptance and after confirming no remaining task depends on them.

## Operations and next gates

On daemon-ops, `python3 arrakis-encryption-migration/check_backup.py` reads all migration tasks and saves an allowlisted receipt. On Caladan, inspect the corresponding native replication tasks. Never assume a saved job ID is still current. Do not use `core.job_abort` for these jobs.

For a deliberate pause, disable the affected task and use the reviewed scoped resumable-receiver stop procedure after verifying the exact target. The one-shot parallel_backup.py records this transition; it is not an unattended rerun command. Diagnose a failure before invoking `replication.run` for the specific task. Never enable destructive restart, remove target data or release source holds merely to clear an error. No automatic cutover is configured.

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

## Dependency and impact review

The task split required coordinated changes to the safety guard, restricted status collector, aggregate incident state, progress checker and operating records. Target datasets are disjoint, avoiding concurrent writes into the same destination. The source snapshot set, encryption, quota, retained history and service paths remain unchanged. Increased concurrency consumes additional NAS disk/CPU/network capacity and can raise latency for other workloads; monitor actual service response as load changes. The operator approved prioritizing migration while Plex is unused.

All meaningful changes require upstream/downstream dependency checks, operational and security impact assessment, verification and sanitized Git publication. This applies to storage, software, UI and documentation as well as firewall rules.

## Migration remains the primary project

Operator instruction, 2026-10-18: continue the Arrakis encryption migration through completion; additional requests are parallel work and do not replace or cancel it. Preserve this priority across session handoffs. Explicit later pause/cancellation instructions still apply. Safety gates remain mandatory; do not perform destructive cutover when evidence is incomplete or failed. Native replication, one-minute destination guard and five-minute metadata verification run independently of chat turns.

## Completed-dataset verification and inherited-property correction

Read-only verification found that snapshot GUIDs were preserved but ACL type, ACL inheritance and default record size differed at the destination. Arrakis used source defaults or inheritance from outside the replicated roots; those values did not carry into the Caladan staging parent. The dedicated unshared production staging parent was explicitly set to NFSv4 ACL type, passthrough inheritance and 128 KiB record size. Explicit 1 MiB child settings remain intact. No file ACL rewrite, source-property change or data deletion was performed; the previous parent settings are checkpointed on Caladan.

ISO, daemon-logs, HOME and DATA have passed snapshot GUID coverage, encryption, readonly, no-partial-receive and selected filesystem-property checks. Snapshot-root ACL checks are separate; consult root-acl-verification.json for exact coverage. Snapshot directories must first be accessed through the native filesystem API: an untriggered snapshot mount initially returned DISABLED ACL information, which is not accepted as valid ACL verification.

`completion_verifier.py` runs every five minutes as native cron 53 with a pinned code hash and root-readable frozen source metadata manifest. It is read-only and records `/var/run/daemon-arrakis-verification.json`. Unfinished tasks wait; failed transfers, mismatched GUIDs/properties or unavailable checks block verification. Passing all metadata gates means READY_FOR_CONTENT_VERIFICATION, never approval for cutover. Phoenix's existing observer carries this result; failures or receipts older than ten minutes generate migration incidents. Four completion-gate tests and eight incident tests passed, followed by a live partial-copy check with four completed datasets passing and no migration incidents.

The source metadata manifest stays local to the lab. Content checks, recursive ACL acceptance where relevant, isolated recovery, final synchronization and service cutover remain outstanding. The four larger transfers are still running; this is not completed Arrakis encryption.

## Security follow-up during migration

Earlier receipts verify daily assessment automation for eleven hosts, a Git CLI upgrade from 2.46.0-3 to 2.102.0, and Wazuh Fleet enrollment with recent indexed events at that verification time. The latest cached enterprise assessment still contains vulnerability matches, including fix-available matches for the media hosts and Argus. Counts are package/advisory matches and do not prove exploitation; absence of a reported fixed version is not proof of safety.

Live media checks show the reviewed updates installed, but Plex, Media Ops and Media Download still run kernel 6.12.0-211.64.1 while 211.66.1 is installed. Kernel activation requires a coordinated reboot; old kernel retention also needs review after successful boot. Do not claim those vulnerabilities fully remediated. Broader Wazuh/Elastic coverage and vulnerability remediation require current acceptance evidence. No disruptive media reboot or new active security scan was performed during this migration check.

## Additional acceptance and capacity evidence

A complete 792 MB ISO passed cross-host snapshot checksum, ownership and mode comparison. Current Arrakis allocation supports investigating a current-data-only encrypted working copy while retaining originals and historical snapshots; duplicating all history would breach the 2 TiB reserve. See CUTOVER-PREFLIGHT.md for measurements, dependency limits and the gated sequence. This is planning evidence, not a performed cutover.

## Local encrypted-copy rehearsal — verified 2026-10-18

A disposable Arrakis-local rehearsal passed initial and incremental recursive ZFS transfers from an unencrypted source into an independently encrypted destination. Checks passed for full synthetic-file content, ownership, mode, user extended attributes, NFSv4 ACLs, read-only target state and explicit 1 MiB child record size. The synthetic datasets and ephemeral root-readable test key were removed. Production data, shares and recovery tasks were not modified by the rehearsal.

Evidence: rehearse_local_encryption.py and local-encryption-rehearsal.json. The rehearsal does not prove production key escrow, boot-time unlocking, full application recovery or final-cutover acceptance. Those gates remain required. Four production recovery tasks remain active; four are complete. Production Arrakis encryption is not yet deployed.

## Production key-recovery mechanism preflight — 2026-10-18

The existing protected CMS recipient on CTRL was rechecked: root-owned 0600 private key, private parent directory, matching certificate/public key, certificate valid for at least the next thirty days, and successful synthetic in-memory encryption/decryption round trip. No production Arrakis dataset key was generated, changed or exported. See check_recovery_recipient.py and recovery-recipient-preflight.json.

Production-key acceptance still requires generating a distinct Arrakis dataset key, retaining it through the supported TrueNAS key-management mechanism, encrypting its recovery export to this recipient, keeping protected recovery copies through the established CTRL/Forge workflow, and validating the actual key against the new encryption root. Confirm normal boot/unlock dependencies and restore access before production cutover. A synthetic envelope test does not prove those future steps. Encryption of stored data does not replace access control or protect against an already-authorized online compromise.

Current replication remains active. A later snapshot coverage check matched 251 of 346 expected snapshot GUIDs without mismatches; snapshot counts are not byte-progress percentages. Four completed datasets pass their metadata gates, while the four large tasks continue. No originals deleted, shares switched or production keys created.
