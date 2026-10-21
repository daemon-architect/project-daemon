# Controlled promotion and recovery

These scripts are an environment-specific migration implementation, not an unattended installer for arbitrary hosts. Replace the explicit controller address placeholder in `cutover.py` inside the protected deployment workspace. Preserve pinned SSH host keys; never use permissive host-key acceptance to make a migration pass.

## Required evidence before promotion

- Verified recovery archive and independent replica, with current manifest younger than 48 hours.
- Candidate VM543 stopped, no NIC, no passthrough, onboot disabled.
- A 64 GiB local candidate disk with 1 GiB EFI, 56 GiB ext4 root in `ctrlvg`, remaining VG reserve and swap file.
- Isolated EFI boot, native guest agent, no network/default route and disabled copied automation.
- Current production package parity, permitting only six LVM support dependencies.
- Current configuration synchronized and isolated authenticated Phoenix acceptance.
- Protected `current.json` state `staged_application_verified`; private package-parity receipt with no differences.
- Existing source identity is VM523, and both source and target volumes match the independently inspected configuration.

The private receipts, credentials, unit originals and ACL manifests are deliberately excluded from Git. Re-create them from the authorized environment; do not invent a successful state marker.

## Promotion

Place reviewed source under `/var/lib/daemon/controller-replacement` with root-only permissions. Run `cutover.py` from Forge, using an independent management connection that does not depend on the controller being available. A bounded systemd worker writes protected progress to `cutover.json`.

The worker pauses UI/cron/timers, drains activating controller jobs and requests a graceful guest shutdown. It preserves EFI variables, mounts the original root read-only and the candidate read-write, synchronizes current application/configuration/state/log roots, and performs checksum comparisons across five critical roots. Filesystem ACLs are captured and restored natively because the offline FUSE path does not support the required ACL writes reliably.

After clean unmount, it prepares the candidate with automation masked. It moves only the new disk into the existing production VM, retains the original root as an unused disk, and boots from the new disk. The network identity, VMID, EFI disk and service paths remain unchanged. Native acceptance verifies root layout, available space and HTTPS authentication. Existing pinned SSH access must work before previously active automation is restored.

## Failure handling

Before automation activation, failure invokes guarded rollback to the retained original disk. If the replacement boot altered EFI variables, the preserved EFI image is restored while the guest is stopped. The original system is then started. After automation activation, the worker stops for diagnosis rather than automatically replaying old controller state.

The first production attempt reached all five checksum gates but failed during mount cleanup: guestmount deleted its PID file before the script read it. Automatic rollback restarted the original controller; authenticated desktop/mobile checks passed. The corrected implementation reads the PID before unmount, then waits for process exit. An actual read-only mount/unmount rehearsal passed before retry.

## Post-promotion acceptance

Verify the live root and reserve with `findmnt /`, `lvs`, `vgs`, and `swapon --show`. Check the API, console and terminal services; anonymous protected API rejection; authenticated desktop/mobile views; retained SSH identity; archive mount dependencies; logging/security agents; scheduled operations and failed units. Confirm the VM boots from local storage and the optical drive has no NAS ISO dependency.

Create and verify a fresh recovery copy of the new system before retiring any staging artifacts. The retained original production root is a rollback disk, not an active second controller. Never boot both copies with network access. Do not delete the original disk merely because an HTTP request succeeds.

## Non-pruning post-cutover recovery copy

`preserve_recovery.py` requires a successful cutover and a completed newer controller backup. It creates a separate Forge-local promotion directory, copies and SHA-256 verifies the archive, runs native VMA verification through zstd, then copies and verifies the archive on Caladan. Existing archives are never overwritten; an existing destination must match exactly. It does not prune established recovery sets or update their current manifests. Failed partial copies remain local for diagnosis. The original controller disk and previous recovery generations remain retained.

## Final verified result — 2026-10-21

The corrected production cutover passed. The new controller root has approximately 29 GiB free, with 7 GiB VG reserve. The fresh backup passed native VMA verification and SHA-256 comparison on Forge and Caladan. The disconnected build VM and only its own scratch disks were removed after recovery acceptance. The production VM identity and its original inactive rollback disk remain retained. Existing recovery sets were not pruned. The prior current recovery-set manifests were not rewritten by the non-pruning supplemental copy.
