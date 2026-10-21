# Verified original-filesystem retirement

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

## Deployment status

The scheduled recovery gate passed. Original retirement was started after the non-destructive preview passed. Consult Phoenix operational receipts for final completion and capacity results; this source publication does not claim a completed run.
