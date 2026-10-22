# Post-migration verification and capacity review

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

## Unattended replication acceptance

The first daily schedule after activation is 21 October 2026, 01:00–01:35 America/New_York. Manual replication success is not scheduled-execution evidence. The existing five-minute read-only metadata worker now evaluates the daily window after 01:50. Before the first window it explicitly reports `WAITING_FIRST_WINDOW`.

After the deadline it requires enabled automatic tasks, native FINISHED timestamps after 01:00 and expected midnight snapshots on all thirteen recovery datasets. Missing snapshots, disabled tasks or old/failed completion records produce FAIL and a `migration:scheduled-recovery` incident in Phoenix. Between midnight and the next deadline it checks the previous completed window. The original baseline/property/encryption checks remain intact. This tests native scheduled completion and snapshot presence; it does not substitute for cross-host file-content checks or a restore.

Source and destination clocks use America/New_York. If the snapshot naming convention, timezone, replication schedule, dataset inventory or task identity changes, update this verifier and its tests together. The installed cadence remains every five minutes; updating the source also requires updating the hash-pinned cron command through `fix_production_verifier.py`. `migration_status.py` exposes the bounded result through the existing forced observer, and `migration_incidents.py` raises failures through the existing model. No new listener or administrative access was added.

## Isolated controller restore

`stage_production_restore.py` copies the most recent controller archive from the accepted encrypted production recovery snapshot into temporary encrypted backup staging. It hashes the copy, preserves the native archive filename and assigns only the staged directory/file to the existing backup-share owner with modes 0700/0600. The immutable source and share policy remain unchanged.

`launch_production_restore.py` starts `production_restore_worker.py` independently of chat on Forge. It rechecks the full archive checksum, requires free local storage, restores VM995 stopped, removes every network interface and passthrough/CD-ROM/hook/extra-argument device before boot, and verifies all disks are local. The guest agent checks loopback-only networking, Phoenix API service, readable project records and restricted recovery-key permissions. It also decrypts existing recovery escrow in memory and reports only booleans, never key material. The disposable guest is shut down and removed after the test; production is not rolled back. This tests the selected controller backup, not every enterprise guest or a network-wide recovery.

Do not rerun an occupied test VM or overwrite a previous checkpoint. Local worker state is `/var/lib/daemon/production-recovery-restore-test/current.json` on Forge. Review that receipt before cleanup or retry.

## Capacity and retention review

At review, Arrakis is ONLINE with about 3.64 TB pool headroom and 1.60 TB remaining under the encrypted tree's 12 TiB aggregate quota. The eight retained original roots account for 16.32 TB of ZFS used space; no active NFS or SMB export references those roots. They remain read-only. These are accounting measurements, not a guaranteed destruction/reclaim estimate.

All eleven running enterprise guests have recent backups, with 5–12 copies each. Current native policy combines keep-last 7, daily 7, weekly 4, monthly 3 and yearly 1; this is not a strict ten-copy cap. A hypothetical ten-copy cap identifies 17 older files totaling approximately 472.66 GB logical archive size. Snapshots may retain those blocks, so file pruning alone does not guarantee that much free space. No pruning was executed.

Recommended order: observe the first automatic replication window; pass isolated restore; review all consumers, holds and snapshot dependencies; then obtain a concrete source-retirement decision. Retain multiple independent restore points per VM. Do not raise aggregate quota into the reserved headroom or remove original datasets simply because their exports moved. Caladan retains its 2 TiB reserve guard and destination history; unlimited retention is not a sustainable long-term capacity policy.

This task authorizes review and recovery tests, not deletion of the original migration rollback copy. Retained-original retirement and any snapshot/history pruning remain separate actions requiring a precise reviewed deletion set.

The metadata monitor currently verifies the retained historical snapshot manifest. A later snapshot-retention change must also introduce a versioned, newly accepted recovery baseline while preserving the old manifest as historical evidence. Otherwise intentional pruning would correctly appear as missing historical snapshots. Do not suppress those alerts or silently rewrite the old evidence. Indirect references inside arbitrary custom scripts were not exhaustively audited during this bounded capacity review; a retirement implementation must close that gap.

## Observed restore result

The isolated controller restore passed: archive checksum, boot with no network interfaces, local Phoenix API service, readable project records, restricted key permissions and in-memory escrow decryption all succeeded. The test VM and its temporary staged archive were removed afterward; source recovery data was preserved. See `production-restore-verification.json`. This is bounded controller acceptance, not a browser or full enterprise failover test.
