# Recovery capacity and update-gate dependency repair

> **Status reconciled 22 October 2026:** The seven-archive local/Caladan recovery chain completed acceptance and the obsolete migration hold was released. The copying/pending statements below are the original deployment checkpoint; see [later acceptance](../media-update-recovery/README.md). [Current delivery status](../../docs/CURRENT-STATUS.md).

Implemented 2026-10-21. Nightly VM backups to the encrypted NAS were succeeding, but the separate Forge-local and Caladan recovery chain had stopped. Update permits correctly remained held because their verified recovery receipt was stale. Do not bypass that gate to clear a dashboard warning.

## Root cause and measured repair

The selected seven-VM recovery set grew to 40,175,856,223 bytes. The dedicated 128 GiB filesystem could no longer satisfy its two-retained-plus-one-staging-set capacity rule with a 20 GiB reserve. A separate free-space guard also failed. Both prior verified sets were preserved.

`expand_recovery.py` grows only the named dedicated thin LV from 128 to 160 GiB, then expands its existing ext4 filesystem. It requires the exact mount/device, expected starting size, healthy pool headroom and metadata utilization before proceeding. It saves local VG metadata privately. VM disks are untouched. Expansion is not readily reversible: do not restore VG metadata onto live storage or attempt an online shrink as rollback. If filesystem growth fails, keep the enlarged LV and diagnose the filesystem safely.

`critical_replica.py` is the complete installed worker. It preserves source/destination checksums, native VMA verification, source-change checks, completion-log requirements, dedicated mount checks, reserve policy and two retained verified sets. The offline root CA is backed up monthly, so its source freshness allowance is 35 days; active core backups remain limited to 48 hours. Each manifest now records source completion time and permitted source age. This is a cadence-specific exception, not a blanket relaxation.

The existing Caladan service retention hook now uses keep-last 5 for each of its seven VM IDs, replacing keep-last 7. Pruning remains a post-success action, after verification. It is not run merely by loading the configuration.

`20-caladan-chain.conf` adds OnSuccess to the local recovery service. Install it under `/etc/systemd/system/daemon-critical-backup-replica.service.d/`, then run `systemctl daemon-reload`. The existing Caladan service begins only after successful local copy/verification. Existing file locks prevent concurrent writers; its timer remains a fallback. No new listener or privileged identity is introduced.

## Operations and validation

After reviewing capacity and dependencies, deploy the worker to `/usr/local/sbin/daemon-critical-backup-replica`, preserving ownership/mode and a root-only copy of the prior file. The capacity script is specific to this reviewed volume and refuses other starting sizes.

```sh
python3 -m unittest discover -s . -p test_critical_replica.py
systemctl start --no-block daemon-critical-backup-replica.service
systemctl show daemon-critical-backup-replica.service -p ActiveState -p SubState -p Result
systemctl show daemon-caladan-replica.service -p ActiveState -p SubState -p Result
```

Five tests cover monthly and daily freshness, missing completion logs and the free-space reserve. Monitor until the local manifest is new, all seven archives pass native validation, the Caladan receipt is verified for that same set, and the update gate accepts it. A running service or staged-byte count is not completed acceptance.

At publication the local copy was running with about 5.4 GB staged; both prior sets remained intact. Destination completion and update-hold release remain pending. The media-update gate still needs its backup-location dependency reviewed: current nightly media backups are on BACKUP, while the existing coordinator checks the older dedicated backup-caladan copy path. Do not silently substitute mere source existence for independent recovery evidence.

Rollback: restore the saved worker and retention drop-in after checking no active copy conflicts; remove only the new OnSuccess drop-in and daemon-reload. Keep the larger filesystem. No source archives or verified recovery sets were manually deleted for this repair.

## Vulnerability triage context

Four core hosts run kernel 6.12.113 and retain older kernels. A signed repository metadata refresh confirms 6.12.113-1 remains the native kernel metapackage candidate. Critical scanner records include old installed kernel packages and default-status metapackage findings. This does not prove every finding is exploitable or patched. No kernel purge, update or reboot was performed while recovery prerequisites failed. Preserve a working fallback kernel when later reviewing obsolete-package removal.
