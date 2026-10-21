# Expandable controller replacement

Approved design: a 64 GiB Forge-local system disk, a 1 GiB EFI partition, an LVM physical volume occupying the remaining disk, a 56 GiB ext4 root LV, a 2 GiB swap file within root, and remaining VG space reserved for expansion. The production controller has been promoted to this layout with its existing VM and network identity retained. This is a migration from a verified recovery copy, followed by current-state synchronization; it is not a fresh application installation. See [cutover and recovery](CUTOVER.md) and the dated acceptance receipt for exact verification scope. The original root disk remains inactive for rollback.

## Actual build inputs

- `restore_candidate.py`: runs on Forge, verifies the selected controller archive against its existing SHA-256 manifest, restores it into unused candidate VM543 without starting, removes all network and passthrough interfaces, disables automatic boot, and allocates a new 64 GiB local disk.
- `convert_disk.py`: runs on Forge only after the exact offline restore state passes. Copies the restored root filesystem read-only into a newly created LVM root, checks and grows ext4, copies the EFI filesystem, and uses an offline guest appliance to prepare boot support. The source guest disk remains retained; production disks are never inputs to a write operation.
- `prepare_guest.py`: runs only inside the disconnected candidate disk through virt-customize. Converts swap to a file, records originals locally, and masks copied timers, controller action services, cron and enrollment agents before any guest boot. Identity and secret files remain inside lab storage and are not exported.

Dependencies: existing Proxmox recovery manifest and completed controller archive, local-lvm headroom, qm/qmrestore/pvesm, guestfish and virt-customize, official configured Debian package repositories. The target Debian system needs lvm2 in its initramfs and a working EFI fallback loader. Configuration paths and command-level implementation are in the scripts. Scripts intentionally reject unexpected VM identity, state, device mapping or occupied slots.

## Execution and stop conditions

Place these files under `/var/lib/daemon/controller-replacement` on Forge, root-only. Run `python3 restore_candidate.py` through a bounded systemd job. Read `current.json`; do not launch conversion until `offline_restore_ready`. Run `python3 convert_disk.py` as a separate bounded job. A failure stops progress and leaves protected error logs on Forge; do not blindly retry disk initialization. These scripts are stateful one-time migration procedures, not general-purpose provisioning automation.

A successful disk conversion is still not production acceptance. First boot must have no NIC, automatic startup disabled, and copied automation masked. Use the native guest agent to confirm root mount, VG/LV free space, swap, kernel, EFI boot and disabled operations. Then validate current application configuration, certificates, authentication, collectors, consoles, storage dependencies and backups. Synchronize changes since the source backup. Do not run two active controllers or duplicate enrollment identities. Preserve production VM and service identity where possible to avoid changing backup membership and hardcoded console/recovery consumers.

## Promotion implementation

- `verify_boot.py` verifies the disconnected candidate root, EFI, swap and disabled automation.
- `collect_final_acl.py` and `apply_final_acl.py` preserve native filesystem ACLs across the offline copy.
- `mask_guest.py` records unit originals and disables copied automation before first boot.
- `activate_guest.py` restores UI services first, verifies authenticated and anonymous access behavior, and then restores previously active automation.
- `cutover.py` implements the final stopped-source synchronization, checksum gates, disk reassignment, SSH checks and guarded rollback.

[The detailed runbook](CUTOVER.md) describes stop conditions, dependencies, the first attempt's automatic rollback and the corrected mount cleanup sequence. `acceptance.json` contains only selected verified results, not protected configuration, secret material or raw event content.

## Future growth

The root LV can grow into the approximately 7 GiB reserved in `ctrlvg` without moving a trailing swap partition. For growth beyond the virtual disk, extend the Proxmox disk, grow the final PV partition, resize the PV, and extend the LV/filesystem only after confirming the live device mapping and a verified recovery copy. Do not hardcode a disk device from an older boot. Capacity monitoring and archive retention still matter; expansion does not replace them.
