# Seven-dataset recovery acceptance checkpoint

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

Observed 18 October 2026. Seven native recovery tasks are FINISHED: MEDIA, TIME_MACHINE_X, VM, ISO, daemon-logs, HOME and DATA. BACKUP remains RUNNING. This is encrypted recovery staging on Caladan, not completion of Arrakis encryption or a production cutover.

The independent verifier reports PASS for all seven completed roots: expected snapshot GUIDs, selected filesystem properties, encryption/key availability, read-only state and absence of partial-receive state. Their expected snapshot counts are 60, 76, 30, 30, 30, 30 and 60 respectively (316 total). Snapshot counts are not transfer-byte percentages.

Native immutable snapshot-root ACL comparison matches source and destination NFSv4 ACLs for all seven. This does not validate every file ACL recursively.

A bounded complete 50,000,000-byte file from MEDIA's child-dataset snapshot matched SHA-256, ownership and mode. Child datasets must be inspected through their own snapshots: walking the parent snapshot alone does not traverse a mounted child's contents. A disabled one-shot native root verification job read protected content without changing file permissions; the job and temporary worker were removed afterward. No matching bounded sample was found for TIME_MACHINE_X under the inspection limit; no content or restore success is claimed for that dataset. The check does not validate all media or any application-level recovery.

Both source and destination pools were healthy. Caladan's destination had approximately 11.19 TB available at the progress checkpoint; the independent guard reported healthy. A 40.3-second passive sample measured BACKUP at 99.5 MiB/s and aggregate NAS receive traffic at 942.8 Mb/s, almost entirely on one 1 Gb LACP member. CPU averaged 8.9% busy and sampled disk busy percentages remained below 15%. These observations support a single-flow link limit for this sample; they are not a sustained performance guarantee.

Native progress reported about 9.35 TB remaining in the current BACKUP stream at the rate sample, implying approximately 25 hours if that rate persists. This is not an ETA for full migration, content/recovery acceptance, final synchronization or production cutover. Do not restart the stream or change LACP merely to chase aggregate link capacity.

## Evidence

- [Seven-root ACL comparison](root-acl-verification.json)
- [Bounded content result and explicit gap](completed-content-verification.json)
- [Temporary job cleanup](completed-content-cleanup.json)

## Next acceptance gates

Finish BACKUP without interrupting the native receiver. Validate its snapshots and ACLs; complete representative content and isolated recovery acceptance, especially the unverified backup-set recovery path. Then verify/escrow production Arrakis keys, repeat capacity/dependency gates, and follow the existing [cutover preflight](CUTOVER-PREFLIGHT.md). Retain original datasets and snapshot holds. Update installation permits remain denied during migration and until recovery gates pass. No source deletion, share change, automatic reboot or migration interruption was performed.
