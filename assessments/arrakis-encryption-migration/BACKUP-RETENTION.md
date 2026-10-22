# Backup retention during encryption migration

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

Completed 2026-10-18: user-authorized one-time cleanup of the Arrakis BACKUP store, retaining ten newest successful-log backup copies per eligible VM. This is not an unattended retention schedule.

## Verified outcome

- Removed 196 redundant native archives across 36 VM groups: 2,190,964,415,662 logical bytes (2.19 TB).
- Each affected VM retained ten archives with successful completion logs, nontrivial file sizes and regular-file checks. These checks do not prove full restore validity.
- Native inventory decreased from 625 to 429 archives. Every unchanged VM group's original indexed backups remained present.
- Ten additional archives outside the native dump directory were excluded from cleanup. Caladan backup storage and sealed baseline storage were not modified.
- VM 101 (Phoenix canary) was excluded: tiny archives and no current disk entries. All its archives were preserved.
- Source pool ONLINE; migration snapshot GUID and protective hold identical before and after cleanup. No snapshots, replication settings, holds, shares, keys or production guest disks changed.

## Dependency and conflict checks

The active recovery transfer reads a fixed ZFS snapshot, not the mutable live directory. Pruning through Proxmox therefore does not remove the blocks needed by that transfer. Its encrypted destination and guard remained healthy during the operation. Deleting live archives does not reduce this running snapshot stream or immediately reclaim snapshot-held physical space.

The initial recursive inventory and native pruning preview differed because the recursive inventory included ten archives outside Proxmox's normal directory, and the initial success-based candidate count excluded the tiny canary archives. Final selection used the native inventory, successful retained-copy checks and recovery-note/protected-sidecar exclusions.

Each VM was checked for concurrent native backup/restore work, unchanged prune selection, ten retained successful-log copies, and all expected kept archive identities. Native pruning honors archive protection. Groups containing recovery/baseline/protection references in proposed removals are skipped. Raw notes stay on Forge and are never exported.

## Operations and remaining gates

`prune_backups_keep_ten.py` defaults to preview. The explicit `--apply` option performs native per-VM pruning after gates pass. A protected on-host checkpoint is updated after each completed group, with a final local result receipt. The tool is specific to this migration and its held snapshot; it is not a general-purpose scheduler.

Retain the migration snapshot and originals through acceptance. The later current-data-only encrypted working copy must use a new, verified post-prune snapshot boundary to benefit from the smaller live backup set; copying the original boundary would copy the removed archives again. Preserve the existing snapshot verification manifest and recovery history. Do not reclaim snapshot history until recovery and cutover acceptance permit it.

Recovery of a removed live archive, if needed, is available from the retained source snapshot; restore an individual archive with its metadata rather than rolling back the entire live dataset. No recovery restore was executed as part of this cleanup.

See `backup-retention-result.json` for per-VM counts and `prune_backups_keep_ten.py` for the implementation. No passwords, private keys, tokens, WAN/VPN addresses or credential-bearing VM notes are included.
