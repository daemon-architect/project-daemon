# Graceful VM shutdown dependency

This is the actual deployed Forge VM-only shutdown backend. The restore-verification change adds `enterprise-restore` to its active-job blockers, so an owned restore or commissioning job cannot be interrupted by this manual workflow. It does not shut down Forge or either NAS.

Requires the approved Forge hostname, Proxmox CLI, Python 3 and systemd. Install only after preserving any existing backend and reviewing the local VM ordering:

```sh
install -d -m 0700 /var/lib/daemon/vm-shutdown
install -m 0755 daemon_vm_shutdown.py /usr/local/sbin/daemon-vm-shutdown
/usr/local/sbin/daemon-vm-shutdown --status
```

`--execute` starts a detached graceful shutdown of all running guests. It holds active timers, cron and the Proxmox scheduler, records every stop and refuses active maintenance, locked guests or unexpected states. It never force-stops a guest. Do not run it as an acceptance test while using services. Schedules remain held until a reviewed `--resume-schedules` or host reboot; restoring schedules can allow scheduled jobs to run again.

The deployed source hash is included in the parent verification receipt. This change verified the new blocker and source syntax; it did not execute a new environment shutdown. Rollback restores the prior reviewed backend from its root-only checkpoint, while retaining current stop/hold receipts and reconciling any active restore before changing its guard.
