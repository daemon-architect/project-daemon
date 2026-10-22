# Encrypted working-data cutover

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

Status: production cutover completed and verified on 20 October 2026. All thirteen encrypted working datasets are serving production; ten shares and two home references point to them. Both final copies passed bounded acceptance, real client storage I/O passed, media services are active, and native key retention is verified. Originals remain read-only. This record must be read with the timestamped acceptance receipts, not as permission to rerun a migration.

## Scope and evidence

The initial working copy, online catch-up and final frozen-source incremental copy each cover thirteen filesystems. The final working copy passed native snapshot identity checks, filesystem safety properties, root ACLs, twenty-five bounded file samples and separate complete bounded checks for empty/container filesystems. This is not a full-file checksum of all data or an application restore test. An independent encrypted recovery copy must pass the same final snapshot identity and cross-host bounded content checks before production paths can change.

Original datasets and held snapshots remain in place. The cutover freezes originals read-only; it does not erase them. Legacy and system datasets outside the migration plan are not included in the encryption claim. Stored recovery keys remain in the established protected mechanisms; no keys, configuration database, private manifest, account data or raw operational checkpoint belongs in this repository.

## Dependencies and maintenance boundaries

Three media guests use Forge shared-folder mappings. Their guest-visible mount paths and application configuration remain unchanged. Forge must disconnect four SMB mounts and three NFS storage definitions during maintenance. Existing Proxmox storage IDs are preserved so stopped-guest references and backup jobs retain their identifiers. LOG's archive has a systemd automount as well as a mount unit, and its archive script checks the exact NFS source. Both references must change together. Live local log ingestion remains running.

The native NAS has ten shares and two account-home references in scope. Share names, authorization, credentials and ACLs are preserved. The installed public account-home update method implicitly copies contents and strips destination ACLs, even with home creation disabled. Consequently the reviewed migration changes only the home metadata through the native datastore and regenerates the user configuration; it does not invoke that copying method.

Snapshot coverage must include the encrypted working datasets after cutover. The existing recursive task retains its schedule, includes the encrypted subtree and excludes retained original roots. Retained originals remain available for reconciliation and recovery; no source-retirement action is included.

## Ordered operation

Prerequisites: the established private working-copy plans and key/restore gates; both pools healthy; at least the configured reserve; completed online catch-up acceptance; current independent recovery; no conflicting native or hypervisor job; authorized administrative access; reviewed host inventory and guest IDs. These scripts are environment-specific. Do not run the recorded guest IDs or paths on another installation without replacing and checking the inventory.

1. On Arrakis, stage `cutover_prepare.py`, `cutover_nas.py`, `final_sync_worker.py`, `final_acceptance_watcher.py` and the existing content-verification workers under the protected migration runtime. Run `python3 cutover_prepare.py`. It creates a consistent SQLite configuration checkpoint and records share, home, snapshot, service and dataset properties. Expected state: `PREPARED_NOT_QUIESCED`. Preparation does not stop services.
2. On Forge and LOG, run `cutover_clients.py` with JSON on standard input: `{"role":"forge","action":"prepare"}` or `{"role":"log","action":"prepare"}`. The private checkpoint and original configuration files stay on each host. Expected state: `PREPARED`.
3. Invoke the corresponding `pause` actions. Forge uses graceful guest shutdown without force and refuses running guests with NAS disks outside the reviewed dependency set. Network mounts must disconnect normally. Busy mounts receive a bounded retry; neither lazy unmount nor process killing is substituted. LOG stops its archive timer and waits for its current archive job. A confirmed copy-only `rsync -a` job can be stopped through systemd after verifying it has no source-removal or delete behavior; live ingestion is not stopped. Expected state: `PAUSED` on both hosts.
4. Invoke `verify_paused` on both clients immediately before freezing. `launch_final_sync.py` requires fresh successful receipts, invokes the NAS `freeze` stage, preserves pre-final acceptance receipts and creates a hash-pinned disabled one-shot native cron job. Originals become read-only before the final held snapshot. The worker requires stopped SMB/NFS services, frozen sources, a matching common snapshot, available keys and capacity reserves. It uses resumable incremental receives without forced rollback.
5. Launch the hash-pinned `final_acceptance_watcher.py` only after the copy enters the final-sync phase. Its worker hashes must match the deployed verification code. The exact final-plan filename is allowlisted; arbitrary plan paths are refused. Expected state: `PASS_BOUNDED_ACCEPTANCE`, covering all thirteen filesystems.
6. Run `launch_final_recovery.py` through the established internal transport. It verifies frozen source state, estimates the final delta and transports a private sample manifest directly within the lab. A short hash-pinned native cron launcher stays within the installed command-length limit. Previous recovery receipts and manifests are archived locally before the existing guarded replication and content-verification workers run. Expect `PASS_SNAPSHOT_IDENTITY` and `PASS_BOUNDED_CONTENT` for the same final snapshot. Preserve a bounded matching recovery acceptance receipt on Arrakis; do not export the manifest.
7. Invoke `cutover_nas.py activate` on Arrakis. It refuses mismatching final acceptance, source changes after the final snapshot or partial receives. Targets mount read-only. Shares are disabled while their paths change, and account-home metadata changes without copying data or changing ACLs. Expected state: `PATHS_UPDATED_READONLY`.
8. Invoke `cutover_nas.py release`. The durable checkpoint records that writes may be released before making targets writable. Original share enablement is restored and SMB/NFS start. After this boundary, automatic rollback to old sources is forbidden: new writes require explicit reconciliation first.
9. Run each client's `reconnect_encrypted` action. Forge changes only the reviewed NFS export fields using Proxmox's native storage-config lock and writer, preserving other properties and IDs; it explicitly activates native storage before verifying mounts. Existing SMB share names and guest mappings stay the same. LOG updates its fstab and exact-source check together, reloads systemd and reconnects the archive. Then run each client's `resume` action. Only guests originally running are restarted, and the archive timer is restored to its previous state.
10. Run `cutover_maintenance.py` on Arrakis. Confirm encrypted writable targets, mounted paths, read-only originals, all ten share mappings, two home mappings, healthy services and scheduled snapshots for every active encrypted filesystem. Then verify guest service health, media/library access, archive synchronization and hypervisor storage availability before recording production acceptance.

The internal runner `run_cutover_stage.py HOST ACTION` uses the established protected access helper and retains bounded receipts. That helper's credentials and host-specific trust configuration are intentionally not included here. Direct on-host scripts are supplied so the operation does not depend on undocumented UI clicks.

## Failure handling and rollback

Stop on any failed gate. Retain native errors locally and publish only a sanitized category and outcome. Never delete originals, remove held snapshots, force a receive, or bypass a failed content check to shorten downtime.

Before write release, `cutover_nas.py rollback_before_release` restores original share and home paths, original source read-only properties and prior service state. Client `restore_original` reconnects original mounts; `resume` restores previously running guests and the archive timer. A partial client pause is recoverable through those same checkpoints. Once writes have been released to encrypted targets, the rollback action deliberately refuses: preserve both histories and reconcile new writes before any return to originals.

A first client-pause attempt was stopped before NAS changes and the original service path was restored. The reviewed procedure now handles mount teardown retries, LOG's automount, native API response types, immutable Proxmox export properties and the final-plan verifier allowlist. These are implementation corrections; they are not evidence of data corruption.

## Implementation and validation

- `cutover_prepare.py`: path mapping and private checkpoint creation.
- `cutover_clients.py`: client dependency gates, graceful pause, locked export updates, mount verification and resume.
- `cutover_nas.py`: frozen-source gate, read-only path activation, explicit write-release boundary and guarded rollback.
- `final_sync_worker.py`: final held incremental snapshot and guarded resumable copy.
- `final_acceptance_watcher.py`: bounded automatic acceptance for the final plan.
- `launch_final_sync.py`, `launch_final_recovery.py`: internal launch orchestration with protected manifests and hash pinning.
- `cutover_maintenance.py`: post-cutover snapshot coverage and NAS dependency acceptance.
- `test_cutover_prepare.py`, `test_cutover_gates.py`: path-boundary and no-unsafe-activation/rollback tests.

Validation command: `python3 -m unittest discover -s assessments/arrakis-encryption-migration -p 'test_cutover*.py'`. Syntax checks supplement these tests. Live acceptance receipts are required separately; unit tests do not establish production success.

## Verified closeout

See `production-acceptance.json`, `final-recovery-acceptance.json`, `cutover-maintenance-acceptance.json`, `cutover-storage-io.json`, `cutover-media-services.json`, `cutover-key-retention.json` and `production-phoenix-verification.json`. Phoenix observes `PRODUCTION_ENCRYPTED_VERIFIED` with no remaining local-copy migration alert. The monitor rejects completion without matching path, dataset-count and content-acceptance evidence. Twelve monitor tests and eight cutover safety tests pass.

Guest-agent execution was unavailable for the first service probe. The established SSH transport verified all required services after their existing VPN guards completed startup. No guard was disabled. Storage probes used exclusive temporary files with flush/readback and removed only those created probe files. No user playback, external-client reconnect or NAS reboot test is claimed. The retained plaintext originals and out-of-scope legacy/system datasets mean this is not a claim that every byte on Arrakis is encrypted.

The three media hosts are verified as Rocky Linux 10.2 with active kernel `6.12.0-211.66.1.el10_2.x86_64`, matching the latest kernel already installed on each host. This closes their previously pending kernel-activation step; it is not an assertion that every current vulnerability is remediated or that repositories were checked for newer packages during this cutover.
