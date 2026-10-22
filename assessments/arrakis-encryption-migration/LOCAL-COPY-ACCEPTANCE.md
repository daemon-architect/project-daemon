# Working-copy acceptance and online catch-up

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

## Verified checkpoint — 20 October 2026

All thirteen initial encrypted working datasets completed. Snapshot GUIDs, selected filesystem properties, independent encryption-root inheritance, available keys, read-only state and absence of partial receives passed for all thirteen. The pool was ONLINE with approximately 4.32 TB available before catch-up.

Twenty-five bounded file samples across nine filesystems matched content regions, size, ownership, mode and file ACLs. All thirteen snapshot-root ACLs matched. The other four filesystems contained no nonempty sample files; a separate complete bounded structural comparison verified their directories, empty files or symlinks and ACLs. Destination filesystems were temporarily mounted read-only, then unmounted. No shares or production paths changed.

These checks are not a complete checksum of every file, a new scrub, or full application restore acceptance. Native snapshot identity and receive integrity supplement the bounded independent samples. Initial acceptance receipts remain separate from later catch-up receipts.

## Why another transfer is required

Production remained online during the initial copy. A fresh source snapshot produced a native incremental-stream estimate of 671,616,486,920 bytes. The catch-up copies those later writes before a final maintenance window, reducing the period for which writers will need to pause. Snapshot differences are expected online activity, not evidence that the initial copy failed.

`catchup_worker.py` preserves the initial plan and completion receipt, creates and holds a separate recursive source snapshot, checks every destination against the original baseline, and refuses unexpected destination history. It estimates each incremental stream and requires both the pool reserve and staging-quota reserve to remain available. Streams use resumable native incremental receives without force rollback. The single-worker lock, ten-second capacity/health guards, snapshot GUID comparisons and safety properties are retained. Existing production services continue on originals.

Runtime files under `/var/lib/daemon/arrakis-local-encryption/` remain private: `config.json`, `plan.json`, `catchup-plan.json`, `current.json`, and native error logs. Never publish their operational paths, arbitrary error output or key material. The executable files here use that established configuration rather than embedded production inventory.

## Automatic acceptance

`catchup_acceptance_watcher.py` is invoked once through a disabled native TrueNAS cron entry, with its source hash pinned in the launcher. It checks the copy receipt every thirty seconds for up to six hours, refuses a failed or stale copy, and runs hash-pinned read-only verification workers only after the catch-up completes. Both verification receipts must identify the latest catch-up snapshot and cover all planned filesystems. It does not approve or execute cutover. A timeout or failed assertion stops acceptance and preserves evidence.

`verify_local_working_content.py` checks up to three nonempty files per filesystem, reading bounded beginning/middle/end regions and comparing file metadata and ACLs. `verify_empty_working_datasets.py` compares complete bounded structure when no nonempty sample was found. Source snapshots are immutable; targets must remain read-only and unshared. Root-only local receipts contain counts and outcomes, not filenames or contents.

## Operations, stop conditions and rollback

Use the existing authorized root transport to inspect allowlisted fields in `current.json`: state, phase, completed, total, observed_at, catchup_stream_bytes and estimated_catchup_bytes. Inspect `acceptance-watcher.json` for verification progress. Do not dump the private plan or raw native error logs into Git or chat.

The catch-up launcher is a one-shot native cron job with `enabled=false`; it does not schedule repeat transfers. Do not rerun the worker against an existing catch-up plan. A partial receive requires a separate reviewed resume using the retained snapshot and token, never deletion to restart. To stop deliberately, verify worker PID, start ticks and boot ID, then signal that exact worker. It stops only its own children and retains partial state. The watcher never stops production services.

Before cutover, reconcile current SMB/NFS clients, media shared-filesystem mappings, log-archive jobs, hypervisor storage definitions and stopped-guest references. Current running guests have no active Arrakis virtual disks, but that does not exclude guest mounts or application dependencies. Pause affected writers, take and apply a final synchronized incremental point, refresh the encrypted Caladan recovery copy to that same point, then switch consumers and validate services and recovery. Preserve originals, held snapshots, keys and rollback records throughout. No production cutover or deletion is claimed by this checkpoint.

## Phoenix acceptance monitoring

The existing collector now reads the acceptance watcher's bounded state and observation time. `local_copy_incidents.py` raises an immediate failed incident for STOP or STOP_TIMEOUT. Passing bounded acceptance produces a degraded final-synchronization reminder, never a completed-encryption claim. Existing source-unavailable and copy-heartbeat alerts remain intact. Nine unit tests pass, covering failure, waiting and incomplete-cutover behavior.

`install_acceptance_monitor.py` reproduces the controller integration against the established collector. Place it beside the reviewed incident module and run it as root on CTRL. It checks the expected embedded observer, compiles both updated files, preserves a checkpoint under `/var/backups/daemon/encryption-acceptance-*`, and refreshes the collector/model without restarting application services. To roll back, restore both files from that checkpoint and refresh those same collectors. The installer refuses an already-modified observer instead of silently patching a different deployment.
