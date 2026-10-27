# Verified original-filesystem retirement

System context: [arrakis](../../docs/infrastructure/arrakis.md) · [caladan](../../docs/infrastructure/caladan.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

> **Status reconciled 22 October 2026:** Original retirement is complete. The previously outstanding destination-retention policy was subsequently implemented with [rolling verification](../rolling-recovery-retention/README.md); future expiry acceptance remains distinct. [Current delivery status](../../docs/CURRENT-STATUS.md).

This worker retires only original unencrypted dataset trees named in the accepted local cutover checkpoint. It does not discover candidates by age or broad filesystem globbing. Production encrypted datasets and independent recovery datasets are outside its deletion set.

## Preconditions

The local cutover checkpoint must identify thirteen source/target filesystems in eight original roots and state PRODUCTION_ENCRYPTED_VERIFIED with writes released. A fresh remote recovery receipt must show RECOVERY_METADATA_VERIFIED and scheduled recovery PASS. The trusted orchestrator also verifies the existing isolated restore and in-memory encryption-escrow acceptance receipts. The worker requires imported, unlocked production encryption, mounted writable targets, no partial receive, healthy pool, running NFS/SMB, and no old-path consumers, open file descriptors or dependent clones. Any unexpected dataset, hold, or dependency stops execution.

A nonzero ZFS written counter does not itself prove a file changed. For such originals, zfs diff must succeed with no changes against the accepted final snapshot. This is combined with read-only state and prior bounded migration acceptance; it is not a fresh full content hash of every file.

## Invocation

Run with the established NAS administrative path and Python 3 plus the installed truenas_api_client. Supply JSON on stdin: apply=false for a preview; gate contains the fresh authenticated recovery receipt; restore_verified and escrow_verified come from inspected successful restore evidence. Never fabricate these values. Native paths refer to the existing local migration checkpoint, final-sync plan and root-only retirement receipt. The deployment transport reads evidence through authenticated management access and keeps key material local.

Review the exact preview before apply=true. Only the two known migration hold tags are released. zfs destroy -r is used without force or dependent-clone destruction. The worker processes one original root at a time, updates obsolete snapshot-task exclusions, verifies production mounts, and records progress. On a destroy failure it attempts to restore released holds on snapshots that still exist and stops. Check actual state before any retry; deletion is irreversible, and partial completion is possible. A timeout is not proof that deletion did not happen.

## Validation and recovery

Inspect the retirement receipt and verify every original root is absent, encrypted mounts are present, sharing services are running, pools are healthy, and the independent recovery metadata check remains successful. Measure physical pool capacity separately from logical dataset size; ZFS reclamation can continue after destroy returns. Recheck application access from its consumers. Recovery uses the independently verified encrypted replica and retained backups, not an undo command.

This worker does not prune production backup snapshots or change independent recovery-history retention. Those require their own reviewed snapshot set and common-snapshot GUID checks. Do not remove destination historical snapshots until versioned recovery expectations have been updated and accepted.

## Source backup snapshot cleanup

retire_backup_snapshots.py is a separate guarded worker. It refuses to run until the original-retirement receipt is ORIGINALS_RETIRED. Its exact four-snapshot candidate list contains only source migration/cutover snapshots. The orchestrator verifies five successful backup archives for each active Enterprise guest and obtains the scheduled recovery snapshot GUID from the independent destination. The worker compares that GUID against the source, requires a fresh passing recovery gate, and refuses held snapshots or dependent clones. Preview with apply=false; only after reviewing candidates use apply=true. Keep backup_counts_verified, recovery_guid and gate tied to authenticated live checks, never guessed input.

It preserves the matched overnight snapshot, current backup files and all destination history. Snapshot retirement has no undelete operation. Reconstruct from retained independent recovery if necessary. Installed native daily snapshots currently retain thirty days; destination replication currently retains history without expiry. Those long-term policies require a separate coordinated change to recovery-verifier expectations and are not claimed complete here.

## Verified deployment outcome

On 21 October 2026, all eight original trees were retired after all gates passed. All thirteen original filesystems were confirmed absent, all encrypted targets remained mounted and unlocked, and obsolete snapshot-task exclusions were removed. The two sharing services remained running. Independent recovery metadata and scheduled recovery checks passed.

Four superseded source backup snapshots were then deleted while preserving the matching overnight recovery snapshot. Backup snapshot-held allocation fell from about 5.54 TB to 0.282 TB. Measured pool allocation fell from 89% before retirement to 34% at the initial post-cleanup check, with background reclamation still running. These figures are dated observations, not capacity guarantees. Retained copies and deployed backup retention are documented in the workload-backup-retention implementation.
