# Expandable controller replacement — staged implementation

Approved design: a 64 GiB Forge-local system disk, a 1 GiB EFI partition, an LVM physical volume occupying the remaining disk, a 56 GiB ext4 root LV, a 2 GiB swap file within root, and remaining VG space reserved for expansion. The production controller remains running. This is not a completed cutover or a fresh application installation: the replacement begins with a verified recovery copy to preserve the established configuration, then requires current-state synchronization and acceptance.

## Actual build inputs

- `restore_candidate.py`: runs on Forge, verifies the selected controller archive against its existing SHA-256 manifest, restores it into unused candidate VM543 without starting, removes all network and passthrough interfaces, disables automatic boot, and allocates a new 64 GiB local disk.
- `convert_disk.py`: runs on Forge only after the exact offline restore state passes. Copies the restored root filesystem read-only into a newly created LVM root, checks and grows ext4, copies the EFI filesystem, and uses an offline guest appliance to prepare boot support. The source guest disk remains retained; production disks are never inputs to a write operation.
- `prepare_guest.py`: runs only inside the disconnected candidate disk through virt-customize. Converts swap to a file, records originals locally, and masks copied timers, controller action services, cron and enrollment agents before any guest boot. Identity and secret files remain inside lab storage and are not exported.

Dependencies: existing Proxmox recovery manifest and completed controller archive, local-lvm headroom, qm/qmrestore/pvesm, guestfish and virt-customize, official configured Debian package repositories. The target Debian system needs lvm2 in its initramfs and a working EFI fallback loader. Configuration paths and command-level implementation are in the scripts. Scripts intentionally reject unexpected VM identity, state, device mapping or occupied slots.

## Execution and stop conditions

Place these files under `/var/lib/daemon/controller-replacement` on Forge, root-only. Run `python3 restore_candidate.py` through a bounded systemd job. Read `current.json`; do not launch conversion until `offline_restore_ready`. Run `python3 convert_disk.py` as a separate bounded job. A failure stops progress and leaves protected error logs on Forge; do not blindly retry disk initialization. These scripts are stateful one-time migration procedures, not general-purpose provisioning automation.

A successful disk conversion is still not production acceptance. First boot must have no NIC, automatic startup disabled, and copied automation masked. Use the native guest agent to confirm root mount, VG/LV free space, swap, kernel, EFI boot and disabled operations. Then validate current application configuration, certificates, authentication, collectors, consoles, storage dependencies and backups. Synchronize changes since the source backup. Do not run two active controllers or duplicate enrollment identities. Preserve production VM and service identity where possible to avoid changing backup membership and hardcoded console/recovery consumers.

## Cutover and rollback — pending, not executed

A short controlled cutover requires the latest state synchronized, original controller stopped, only one automation owner, protected management access retained and service acceptance completed. Retain the original disk and offline rollback machine. Switching back must stop the replacement first and restore the original configuration/boot disk; never shrink the new filesystem or attempt to undo LVM growth. Exact final disk reassignment and acceptance receipts must be added after rehearsal; no successful cutover is claimed here.
