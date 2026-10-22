# Verified media recovery automation and migration hold release

> **Status reconciled 22 October 2026:** All three media recovery copies subsequently completed verification and their guarded OS updates ran successfully. See [accepted execution](../media-audit-acceptance/README.md). The copying state below is historical. [Current delivery status](../../docs/CURRENT-STATUS.md).

Implemented 2026-10-21. The repaired critical-recovery chain completed successfully: all seven critical archives were verified locally and on Caladan for the same current set. The existing update coordinator accepted core recovery and the native scheduled NAS recovery check passed. The obsolete migration maintenance hold was released. Core update permits resumed; media permits remained false because their independent backup copies were stale. Automatic reboots and appliance firmware updates remain disabled.

## Media backup dependency repair

Current media VM backups already existed on encrypted BACKUP, but the update gate correctly required recent independent copies on backup-caladan. The new worker copies those completed archives rather than taking another VM snapshot. It does not restart media applications or guests.

`media_recovery.py` selects the latest completed backups for VM IDs 529, 531 and 532 through the native Proxmox API. It requires source age below 48 hours, the expected source directory, successful completion logs, and enough destination headroom. It checks the destination CIFS mount against the configured storage server/share and requires SMB encryption (`seal`). No addresses or credentials are embedded in source.

Each copy is capped at 50 MiB/s, written to a partial file, checksummed, fsynced, checked for source mutation, then atomically renamed. Existing destination collisions must match exactly or the worker stops without replacing them. Native VMA/zstd validation runs on each destination archive. The completion log is copied only after archive validation, keeping the existing update gate from accepting an incomplete new copy. Five-copy pruning occurs only after all three archives pass. Existing VM disks, source archives and active media services are unchanged.

## Deployment and schedules

Prerequisites: Forge's existing Proxmox tools, encrypted NAS mounts, Python, zstd/vma, and `/usr/local/sbin/daemon-critical-backup-replica` from the critical recovery implementation. That existing worker supplies the native archive verification function. Deploy `media_recovery.py` as `/usr/local/sbin/daemon-media-backup-replica`, root-owned mode 0700. Install the service and timer under `/etc/systemd/system/`, root-owned mode 0644.

```sh
python3 -m unittest discover -s . -p test_media_recovery.py
systemd-analyze verify /etc/systemd/system/daemon-media-backup-replica.service /etc/systemd/system/daemon-media-backup-replica.timer
systemctl daemon-reload
systemctl enable --now daemon-media-backup-replica.timer
systemctl start --no-block daemon-media-backup-replica.service
```

The persistent daily timer runs at 11:00 with up to five minutes of jitter. The service has a six-hour deadline, low CPU/I/O scheduling priority, a memory limit and a single-writer lock. Its receipt is `/var/lib/daemon/media-recovery/current.json`. Failed preflights are reported as failed; partial files are not completion evidence. A leftover partial from abrupt termination requires inspection rather than silent overwrite.

Four tests cover successful copy, identical-destination preservation, collision refusal and checksum-failure non-publication. At deployment the worker passed preflight and was copying; full destination acceptance was still pending. This does not claim media updates have run.

## Update gates and rollback

The existing controller `/usr/local/sbin/daemon-internet-update-control` reevaluates permits every fifteen minutes. Its global `maintenance_hold` in `/etc/daemon/internet-update-policy.json` was changed to false only after current core and scheduled recovery acceptance. The original policy was saved privately. Per-host backup gates remain enforced. A valid permit means eligible for scheduled updates, not successfully patched.

To stop this new automation, disable/stop its timer and stop the service deliberately. Inspect any partial files and receipts before retrying; do not remove a verified archive to reset status. Remove only the new service, timer and worker after confirming no active execution, then daemon-reload. Keep verified copies and native retention policy unless separately changing the recovery design. To pause automatic installations, restore the maintenance hold and refresh the existing coordinator; old permits expire automatically.
