# Forge integration reconciliation — 2026-10-25

System context: [forge-01](../../../docs/infrastructure/forge-01.md) · [forge-02](../../../docs/infrastructure/forge-02.md) · [arrakis](../../../docs/infrastructure/arrakis.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

Both cluster members were checked against freshly refreshed, signed repository metadata. Upgrade simulations proposed no package changes or removals. Both use the official Proxmox Trixie no-subscription repository; subscription-only repositories are disabled. Debian repository transport on Forge-01 was upgraded to HTTPS. Signature validation remains mandatory.

Forge-01 has kernel 7.0.14-25 installed but still runs 7.0.14-22. Forge-02 runs 7.0.14-25. No reboot was performed; kernel activation requires a guest-aware maintenance plan, not a misleading claim that installed means active.

Both `/etc/hosts` files now resolve both Forge members and the independent quorum witness. Conflicting existing entries cause the reconciliation script to stop; protected checkpoints permit rollback. Existing unrelated host entries are preserved. This does not create a DNS record on the firewall.

Both Proxmox node Notes panels now include a bounded current-integration section describing management links, individual certificates, quorum, storage, security services and outstanding acceptance gates. Existing notes are retained locally without exporting credential-bearing contents.

The failed transient controller-copy job on Forge-01 was verified obsolete: accepted production cutover, verified recovery archive, removed temporary build VM, running production VM, and no scheduled callers. Its failed state was reset without rerunning the copy or deleting historical evidence. No failed systemd units remained immediately afterward.

SSH already had password and keyboard-interactive login disabled on both hosts. X11 forwarding is now disabled and authentication attempts limited to four on both. Configuration passed `sshd -t` before reload; management access remained working. Root key access and cluster forwarding were retained.

## Login reminder customization

[subscription-reminder.py](subscription-reminder.py) suppresses only the known login popup in `proxmoxlib.js`. It retains the actual subscription API request and response handling; it does not grant a subscription, alter repository signatures or claim vendor support. Both trusted HTTPS endpoints were verified serving the customized script.

The exact source block must match once; unknown future versions are left unchanged and logged as a warning. SHA-256-addressed original files remain under `/var/lib/daemon/proxmox-ui/`. A root-owned `DPkg::Post-Invoke` hook reapplies the customization after package transactions. It cannot prevent package installation when upstream code changes. A previous browser cache may require a reload. The served-code check is not a complete interactive login acceptance test.

Install the reviewed script as `/usr/local/sbin/daemon-proxmox-ui-reminder` mode 0700. Hook `/etc/apt/apt.conf.d/99daemon-proxmox-ui` contains:

```text
DPkg::Post-Invoke { "/usr/local/sbin/daemon-proxmox-ui-reminder >/dev/null 2>&1 || true"; };
```

Rollback: remove that hook first. Restore only the saved original matching the currently installed toolkit version, or reinstall the same signed toolkit package; do not restore an old JavaScript bundle over a newer package. Verify trusted HTTPS and subscription status. No Proxmox or guest restart is needed for this static-file change.

## Remaining work

Witness enrollment and configuration backup, guarded hypervisor updates, guest VLAN/placement and shared writable storage, and controlled failure/restore acceptance remain tracked separately. Automatic guest HA is not enabled. This review did not certify that every vulnerability or historical issue across the environment is resolved.
