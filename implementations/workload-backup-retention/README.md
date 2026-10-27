# Workload-specific backup retention

System context: [forge](../../docs/infrastructure/forge.md) · [arrakis](../../docs/infrastructure/arrakis.md) · [caladan](../../docs/infrastructure/caladan.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

Implemented: the blanket nightly backup job is replaced with explicit guest groups. Active Enterprise and production DMZ services retain five newest successful backups nightly. Range retains three weekly, Sandbox two monthly, and the offline root CA five monthly. Retired rehearsal/recovery guests are excluded from recurring jobs. Protected backups can exceed these limits and require separate review.

The current five-copy policy deliberately uses keep-last=5, not combined daily/weekly/monthly tiers, which can exceed the requested cap. A time-diversified five-slot policy is not implemented.

## Guarded cleanup implementation

prune_five.py is the sanitized deployed five-copy pruning worker. Run on the Proxmox host with its existing authorized administrative account. It requires Python 3 and the installed pvesh CLI; it installs nothing. Pass JSON on stdin containing apply (false for preview), node, storage, dump_directory, vmids (an explicit list of integers), and receipt_path (a protected local checkpoint path). Fill these values from the actual inventory. Run `python3 prune_five.py < /root/retention-input.json` first with apply false; review the full deletion set before setting apply true.

It refuses concurrent restore/backup operations, requires five retained archives with successful backup-log evidence, skips groups with protected/baseline/recovery references, checks that the native prune inventory did not change, calls the native API, and verifies retained files after each group. Success logs and archive sizes are bounded evidence, not full restore tests. No VM disk, guest snapshot, encryption key, or original migration dataset is removed by this worker.

## Scheduling and rebuild

Inventory every VM and assign an explicit group before modifying jobs. Save the existing `/cluster/backup` API response in root-only storage. Inspect installed syntax with `pvesh usage /cluster/backup --command create --verbose`. The deployed native retention properties are keep-last=5, keep-last=3, and keep-last=2 respectively. Enterprise remains at 03:00; Range is Sunday 05:00; Sandbox is day 1 at 07:00; offline root CA is day 1 at 09:00, using the hypervisor's local timezone. Avoid blindly copying guest IDs from another environment. Check archive protection and sealed-baseline dependencies separately.

## Acceptance and rollback

Verify no enabled all-guests backup job remains, every required guest is classified, and archived recovery guests are excluded. Confirm retained archive counts and successful logs. Independently verify pool health, active encrypted mounts and service access. Restoring the saved job definitions reverses scheduling changes; it does not undelete pruned files. Recovery must use retained independent copies or snapshots.

## Migration and capacity limits

Subsequent acceptance completed scheduled recovery and [retired the original unencrypted datasets](../verified-original-retirement/README.md). [Rolling recovery verification and SOURCE retention](../rolling-recovery-retention/README.md) now replace the unbounded-history expectation while preserving historical evidence. Future retention expiry remains separately unverified; completion of this policy change is not proof of a future expiry run.

Removed archive sizes are logical file sizes, not necessarily reclaimed pool bytes. Snapshots and replicas can retain deleted blocks. No claim of automatic destructive original retirement or full-environment restore verification is made.
