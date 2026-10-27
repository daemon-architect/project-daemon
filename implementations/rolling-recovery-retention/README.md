# Rolling encrypted recovery acceptance and retention

System context: [arrakis](../../docs/infrastructure/arrakis.md) · [caladan](../../docs/infrastructure/caladan.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

Implemented 2026-10-21 after original-dataset retirement. Eight native Caladan replication tasks now use SOURCE retention, following the existing 30-day Arrakis periodic snapshot policy. Names, schedules, source/destination paths, encryption and authentication are unchanged. No immediate replication or deletion was launched by this change. Expiry behavior at a future scheduled replication has not yet been observed.

## Why the verifier changed

The migration verifier required a fixed historical snapshot set forever. Legitimate retention would therefore raise false missing-snapshot alarms. The replacement retains the immutable historical manifest for filesystem-property expectations, but checks the current expected midnight snapshot GUID on both source and destination for all thirteen production filesystems. It also requires native scheduled replication completion, destination pool health, encryption and available keys, read-only destinations, matching filesystem properties and no interrupted receive token. A missing source snapshot, source connection failure or inventory-count drift fails closed. This is metadata acceptance, not a replacement for application restore tests.

`completion_verifier.py` is the deployed read-only implementation. It uses TrueNAS's existing zettarepl transport configuration in memory; it does not serialize credentials. The native private API is version-sensitive and must be acceptance-tested after TrueNAS upgrades. `test_verifier.py` covers thirteen GUID mappings, missing source evidence, wrong-day evidence and inventory drift. `retention-acceptance.json` contains a sanitized post-change live receipt.

## Deployment, operations and rollback

Target: Caladan, with the existing TrueNAS Python client and zettarepl libraries. Verifier path: `/mnt/caladan/enterprise/operations/arrakis-migration/completion_verifier.py`. Existing immutable `source-verification-manifest.json` must be present in that directory. Existing cron description: `Arrakis migration metadata acceptance check`, every five minutes. The cron executes only a SHA-256-pinned verifier. Update the file and pin together through the established authorized installer; preserve its prior source and cron command before changing either. No OS package installation is needed.

Run `python3 -m unittest discover -s . -p test_verifier.py` in this implementation directory. On the NAS, execute the existing cron through middleware, then inspect `/var/run/daemon-arrakis-verification.json`. Required acceptance: RECOVERY_METADATA_VERIFIED, rolling_source_guid_v2, scheduled PASS, thirteen expected snapshots, zero missing/mismatched GUIDs and no property issues.

Only after that acceptance, query `replication.query` for the eight existing production recovery tasks. Require each source under `Datastore00/encrypted/`, destination under `caladan/enterprise/arrakis-recovery/production/`, enabled automatic schedules, and existing naming regex. Save the prior retention fields privately. For each verified task ID, the middleware call is `replication.update(ID, {"retention_policy":"SOURCE"})`. Re-query all eight and rerun the existing verifier. On a partial policy-update failure, restore the changed tasks to their prior NONE value.

The installed configuration rollback record is `/home/truenas_admin/.daemon-production-recovery-transition/retention-before.json`. Verifier rollback directories alongside the installed script preserve the prior code and cron-command.json. Restoring NONE stops future expiry; it cannot restore snapshots already expired. Do not restore a historical-baseline verifier after expiry without checking its required snapshots still exist.

## Explicit limits

SOURCE retention is compatible with the current naming regex; CUSTOM is rejected by this TrueNAS version for regex-based tasks. Scheduled auto snapshots are bounded by source policy. Fixed historical migration snapshots outside the replication naming policy are preserved, not claimed as automatically expired. A separate reviewed legacy-history cleanup remains pending. Backup archive counts and snapshot lifetime are separate controls: five retained VM archives do not imply only five historical versions of their blocks.
