# Forge-02 guest and local recovery acceptance

System context: [forge-02](../../../docs/infrastructure/forge-02.md) · [phoenix](../../../docs/infrastructure/phoenix.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

A disposable Debian 13 guest exercised Forge-02 without moving production workloads. It used two virtual CPUs, 2 GiB RAM, an 8 GiB local-LVM disk and DHCP on management VLAN 80. Autostart was disabled. The source image was the existing checksum-verified Debian cloud image; its transfer used trusted SSH and a destination checksum check.

## Verified outcomes

- The guest booted, reached the management gateway and resolved Phoenix through the local DNS path.
- QEMU guest agent was active. A 64 MiB write/fsync/read/hash round trip matched; its temporary file was removed. The timing is an integrity-test observation, not a throughput benchmark.
- Authenticated Phoenix returned HTTP 200 for the serial-console session, opened its WebSocket, and executed a bounded terminal command on the correct host with the expected output and exit code zero.
- A local snapshot-mode backup restored to a second VM. Its NIC and seed CD were removed before boot. The restored guest booted, its agent responded and a backup marker matched.
- Production guest identities, host placements and running states were preserved.
- Both temporary guests, their disks, the test backup, seed and copied image were removed. File cleanup reclaimed 883,967,620 bytes in addition to the temporary VM disk allocations. The cluster returned to 41 guests and no guests on Forge-02.

See `verification.json` for measured results. No production workload was migrated. This tests local backup/restore, not an independent off-host backup, host-loss failover, writable shared-storage access, all VLANs or automatic HA. Graphical VNC on Forge-02 still needs a graphical canary; this acceptance exercised serial console.

## Reproduce the bounded checks

Requires root on Forge-02, the installed Proxmox tools, Python 3, a quorate cluster, sufficient local backup/thin-pool space, and an explicitly disposable source VM 590 named `CHECK-FORGE02` tagged `temporary`. That guest must have Python 3 and the guest agent. Reserve VM 591 for the isolated restore; the script rejects an occupied ID. Do not substitute a production VM.

The guest's intended account, image source, network and signed-repository package installation must be accepted before this drill. These scripts are the actual executed acceptance/cleanup code extracted from the operations transport; they do not depend on the private SSH wrapper. They are not a complete clean guest installer.

```sh
umask 077
python3 check-guest.py > /root/forge02-guest-check.json
python3 run-local-restore.py > /root/forge02-local-restore.json
```

Review the JSON receipts: all intended boolean checks must be true. The restore script creates a marker, runs `vzdump` in snapshot mode to `local`, restores with a unique identity to `local-lvm`, removes networking and the seed CD before boot, then verifies the marker through the agent. It checks production states before and after. Stop on a nonzero exit or failed assertion; inspect the source, restore and task state before retrying. It does not blindly retry a partially completed restore.

Use Phoenix's normal authenticated console and terminal controls for `CHECK-FORGE02`. The browser test used the application's required `X-Phoenix-Operation: 1` request marker; its initial missing-header request was correctly rejected with HTTP 403. No authentication or CSRF check was weakened.

## Cleanup and rollback

After acceptance, inspect the two test VM names/tags and the restore receipt. The cleanup implementation uses that receipt on stdin:

```sh
python3 cleanup-test-guests.py < /root/forge02-local-restore.json
```

It gracefully shuts down and destroys only the named temporary guests, verifies the recorded archive digest before removing that test backup, and removes only the dedicated test seed and cached image copy. It expects the source seed at `local:iso/daemon-forge02-acceptance-seed.iso` and scratch directory `/var/lib/vz/import/daemon-acceptance`; review these prerequisites before using the cleanup elsewhere. Never supply an unrelated backup receipt.

The production rollback is to stop the drill and leave existing production placement untouched. A failed drill may leave temporary guests/artifacts for diagnosis; it does not justify deleting or restoring a production system. Preserve protected diagnostic evidence locally and reconcile Phoenix inventory after cleanup.

## Provisioning findings and limits

The initial generated cloud-init account did not become usable, and the base image had no guest agent. An explicit seed installed the agent from signed Debian repositories. Account creation also required remediation with an explicit existing primary group before it passed. The clean seed builder remains a separate acceptance item; these successful runtime tests are not proof that the first unattended build was correct.

An early password diagnosis relied on a potentially masked API field and was not conclusive. Verification against the actual protected seed confirmed the requested default; no password/hash/seed was exported. Public SSH host identity was obtained through a read-only inspection of the stopped disposable VM's disk. Such inspection with `noload` can omit unreplayed filesystem journal changes; final acceptance therefore uses the live guest and agent rather than treating offline file absence as definitive.
