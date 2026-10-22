# Post-prune recovery acceptance checkpoint

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

Verified 2026-10-18 after native backup cleanup.

The VM dataset completed replication. All 30 expected snapshot GUIDs match; selected dataset properties match; encrypted keys are available; received datasets are read-only and have no resume token. Native snapshot-root NFSv4 ACL comparisons match between source and destination. This is metadata and root-ACL acceptance, not recursive content validation or a boot/restore test.

Five of eight replication tasks have completed: VM, ISO, daemon-logs, HOME and DATA. BACKUP, MEDIA and TIME_MACHINE_X remain in progress. The frozen source manifest hash remains unchanged after live backup pruning. No cutover is approved by these checks.

Read-only post-prune capacity counters: current selected dataset allocation 10,235,921,721,432 bytes; snapshot allocation 4,727,348,226,480 bytes; available 16,589,553,747,848 bytes. Estimated free after a current-data-only local copy: 6,353,632,026,416 bytes (6.35 TB), above the 2 TiB reserve. Actual encrypted allocation, writes and metadata may differ; repeat capacity gates before creation and throughout copying.

Snapshot allocation increased as deleted live-file blocks remained referenced by history. This is expected and is not immediate space reclamation. The later encrypted working copy needs a new verified post-prune snapshot boundary. Preserve the existing held recovery snapshot, its manifest and original datasets through recovery/cutover acceptance.

Evidence: snapshot-coverage-verification.json, root-acl-verification.json and post-prune-capacity.json. These receipts contain only allowlisted metadata; no credentials, WAN/VPN addresses or VM notes.
