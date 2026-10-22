# Encrypted recovery copy: post-transfer acceptance

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

Observed 19 October 2026. All eight native replication tasks completed. All eight roots pass the existing snapshot-GUID, selected-property, encryption, read-only and partial-receive checks. Fresh native snapshot-root ACL comparisons match for all eight. This is recovery staging on Caladan; production Arrakis encryption and cutover remain unfinished.

## New verification

The complete 11,826,791,952-byte BACKUP archive now also passes full cross-host SHA-256, ownership, mode and zstd compressed-stream integrity checks. The temporary verification job and worker were removed. This does not validate the VMA archive structure, boot a restored VM or establish application recovery.

- BACKUP: start, middle and end regions of one 11,826,791,952-byte backup archive match between immutable source and destination snapshots; ownership and mode match.
- TIME_MACHINE_X: the same bounded comparison passes for one 7,699,439,616-byte file. This is not a complete Time Machine restore or validation of the entire backup set.
- Existing recovery recipient: ownership, permissions, matching certificate/private key, thirty-day certificate validity and synthetic CMS round trip pass. No new production dataset key was created.
- Source pool is healthy. Selected current data allocates 10,918,768,631,760 bytes; snapshot allocation is 4,727,584,056,624 bytes. Source availability is 15,906,468,920,456 bytes. Estimated free space after a current-data duplicate is 4,987,700,288,696 bytes, above the 2 TiB reserve. This is allocation planning, not a guaranteed copy size; recheck immediately before creating working datasets.

## Reusable verification commands

The checked-in comparator is a standalone read-only component extracted for reproducibility. Live cross-host orchestration uses the existing protected transports and native scoped worker; it is not included as a credential-bearing deployment shortcut. Its live receipts are separate from the synthetic utility tests.

Prerequisites: Python 3 on Linux, read access to both immutable snapshot files in an already authorized verification environment; the existing `zstd` binary for compressed-stream validation. Do not create new production shares or grant broad access just to run this example. Resolve placeholders privately and verify both paths belong to the same snapshot/file.

```bash
python3 compare_archive.py \
  --source '/approved/source-snapshot/<ARCHIVE>.vma.zst' \
  --copy '/approved/encrypted-copy-snapshot/<ARCHIVE>.vma.zst' \
  --zstd
```

Expected: exit 0 and JSON state PASS with size, SHA-256, ownership, mode and zstd checks true. Output omits paths, content and hashes. Missing tools, unreadable files, mutation, symlink final components, timeout or mismatches must stop acceptance. Parent paths must be trusted immutable snapshot directories. Exit 1 blocks progression; preserve originals and investigate. No file writes or service changes are performed by the comparator, so rollback is removal of the optional utility and its local receipt, not reversal of a data operation. It does not change mounts or install prerequisites.

## Dependency and recovery gates

The source, destination, native replication observer, one-minute guard, five-minute verifier and Phoenix migration view remain linked through the existing interfaces. Metadata READY_FOR_CONTENT_VERIFICATION does not imply production cutover approval. Content receipts supplement that state; they do not bypass it.

Before production cutover: complete isolated archive/application recovery, reconcile all share and guest dependencies including stopped guests, create and validate new Arrakis key escrow, recheck capacity, build distinct encrypted working datasets, verify content/properties, quiesce writers for final synchronization, and validate services after a controlled path switch. Retain plaintext originals and held recovery snapshots throughout. Historical controller-key recovery evidence is not a restore from this newly completed recovery copy. No source deletion, share switch, reboot or production-key creation was performed during these checks.

## Live hypervisor dependency review

All 41 guest records were inspected, including stopped guests. Three storage definitions refer to Arrakis. Nineteen stopped guests retain attached disk/EFI/ISO references on those definitions; checked running guests have no active devices there, but seven unused device references remain. Preserve the storage identifiers and paths or update every affected reference during coordinated cutover. Do not remove retained disks merely because they are marked unused. This check does not cover guest-internal mounts, direct NAS clients or application configuration. See [allowlisted dependency receipt](post-transfer-guest-dependencies.json).
