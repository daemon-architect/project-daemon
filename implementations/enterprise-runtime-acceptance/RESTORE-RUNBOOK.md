# Isolated restore and rebuild acceptance

## What is verified and what is not

The existing encrypted production migration and controller recovery receipts remain dated historical acceptance. This component adds a reusable read-only isolation verifier and negative tests. No new full-environment restore is claimed. A completed backup archive, a booted guest, healthy systemd services and a successful application transaction are distinct gates.

The deployed Forge `PVE::CLI::qmrestore` source was inspected for `storage`, `unique`, `start` and `bwlimit`; `start` defaults to false and bandwidth is KiB/s. The current runtime maintenance checked recent nonempty configured backup copies for ten Enterprise guests, with five copies each. Those metadata checks do not establish archive integrity or successful restore.

## Before restoring

Work from an independent management session on Forge. Do not depend on the controller or operations guest that will be restored/replaced. Confirm management SSH keys remain available after a reboot; an unlocked in-memory agent is not proof of unattended key recovery. Preserve the protected Wi-Fi/WireGuard management path.

Select a specific completed archive with its backup log, expected source identity, and available key recovery material. Keep archive contents and all secrets inside the lab. Verify destination capacity, thin-pool data/metadata headroom, storage health and active backup/replication jobs. Choose an unused temporary VMID from 900–999 and an explicit `RECOVERY-TEST-` name. Production IDs are rejected by the verifier. If the destination, source archive, completed log or capacity is uncertain, stop.

Use these reviewed command forms only after replacing placeholders with locally verified values:

```sh
# On Forge as root. This block restores but does not boot the clone.
set -eu
RESTORE_VMID=994
RESTORE_STORAGE='REPLACE_WITH_REVIEWED_DESTINATION'
BACKUP_ARCHIVE='REPLACE_WITH_VERIFIED_LOCAL_ARCHIVE_PATH'
test ! -e "/etc/pve/qemu-server/${RESTORE_VMID}.conf"
test -f "$BACKUP_ARCHIVE"
qmrestore "$BACKUP_ARCHIVE" "$RESTORE_VMID" \
  --storage "$RESTORE_STORAGE" --unique 1 --start 0 --bwlimit 51200
```

Do not use `--force` against an occupied VMID. The unique option randomizes the MAC address; it does not sanitize guest identities, credentials or enrollment. Keep the restored clone disconnected.

## Isolation before first boot

Inspect configuration locally, keeping credential-bearing descriptions out of exports. Remove every network interface, PCI/USB/host serial passthrough, VirtioFS/shared mapping, hookscript, custom QEMU arguments, external cloud-init customization and unused-volume reference from the disposable clone. Preserve its required boot disks and TPM/EFI state. These operations apply only to the newly restored temporary ID. Set an explicit `RECOVERY-TEST-` name and `onboot=0`.

Run the supplied verifier before any start:

```sh
python3 verify_isolated_restore.py \
  --vmid 994 --storage "$RESTORE_STORAGE" --name RECOVERY-TEST-CTRL
```

The verifier performs no start, stop, removal or configuration change. It requires the expected name, no external devices/networking, no automatic boot, no concurrent lock and disk volumes owned by the disposable VM on the approved destination. A pass proves configuration isolation only. If it rejects a disk naming convention, review the actual storage schema; do not bypass the check.

After an accepted isolation check, an authorized operator may start only that clone:

```sh
qm start 994
qm guest cmd 994 ping
```

A guest-agent ping proves transport readiness, not application recovery. Use the console when the guest intentionally disables command execution; never weaken that security boundary to make a test pass. Inside the isolated guest, verify OS/root storage, expected application versions/configuration, local service health, key availability without revealing key values, and required application data. Network-dependent services may legitimately fail in isolation; document that dependency rather than connecting a duplicate production identity.

## Acceptance matrix

| Gate | Required evidence | Failure behavior |
|---|---|---|
| Backup selection | Completed backup log, correct source, timestamp and nonzero archive | Stop before restore |
| Destination | Pool/LVM health, capacity and concurrent-job checks | Stop before restore |
| Isolation | Verifier PASS before boot; no production disks/shared mappings | Keep clone stopped |
| Boot | New boot identity, expected OS/root filesystem and console/QGA readiness | Keep isolated and diagnose |
| Application | Role-specific local service and data tests | Do not approve cutover |
| Keys | Existing supported recovery operation succeeds; no key output | Stop dependent cutover |
| Integration | Separate staged plan for DNS, PKI, logging, storage and identity | Do not attach an unreviewed clone |
| Cleanup | Confirm temporary ID, exact name and owned disks; preserve receipt | Stop on any identity mismatch |

The new verifier has unit-tested positive isolation and rejection cases. A fresh isolated restore using this wrapper remains pending; earlier dated restore receipts must not be relabeled as that new acceptance.

## Rebuild ordering and remaining inputs

1. Establish physical/switch/firewall management and protected access.
2. Establish host-local boot/recovery storage and hypervisor management.
3. Recover storage appliances, encryption dependencies and shares.
4. Recover controller, DNS/PKI dependencies and logging/monitoring in dependency order.
5. Recover application guests; verify storage, credentials, service endpoints and egress controls.
6. Re-enable scheduled updates, scans, backup/retention and result collectors only after their dependencies pass.
7. Verify actual application transactions and source-to-index security evidence, then reconcile Phoenix and Git.

The current repository has substantial component source and runbooks. It is not yet an independently accepted clean build of the entire environment. Complete bootstrap/configuration separation, network policy templates, cross-system deployment inputs and full isolated rebuild acceptance remain tracked under the reproducibility issue.
