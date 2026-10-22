# Network configuration change detection

Fourteen missing write/attribute audit watches were added across the controller, hypervisor, monitoring server, log server, issuing CA and Wazuh manager. Covered existing paths include hostname, hosts, Debian network directories, systemd network directories and NetworkManager connection configuration. Existing watches are preserved. Missing or symlink paths are skipped; paths created later require reassessment.

This closes an observed monitoring gap without changing addresses, routing, credentials, authentication or network services. The watch captures event metadata, not configuration file contents. Existing audit-log collectors deliver events to the Wazuh manager; existing local rule 120560 recognizes the `system-locale` key. No detection rule or manager restart was necessary.

## Implementation and deployment

`network_metadata_audit.py` is the exact one-time installer executed as root on each selected host. It requires active, mutable auditd; refuses to overwrite an existing managed file; preserves pre-change rule/status receipts in a unique root-only checkpoint; creates `/etc/audit/rules.d/62-daemon-network-metadata.rules` mode 0600 and loads rules using `augenrules --load`. It adds only watches absent from the runtime rule list.

Before running it, verify audit-log collection is configured, existing matching watches cover writes/attributes, audit rules are mutable, and the selected directories are appropriate for that host. Never apply this blindly to appliances or hosts with different policy. Run `python3 network_metadata_audit.py` on the reviewed host. The receipt records exact added paths and checkpoint. No scheduled repeat installer was added: the rules persist and are loaded by existing auditd startup behavior.

## Acceptance and rollback

`probe.py` creates then removes a unique empty extensionless hidden file in `/etc/systemd/network`. It never creates a network unit or reloads networking. Its local receipt includes correlation metadata and must stay local. Verify the matching agent, event time and audit key in the manager alert stream; do not count unrelated alerts as acceptance. Every probe was removed, every local event was recorded, and all six reached rule 120560 in approximately 0.1–1.1 seconds. These were controlled synthetic alerts, not evidence of an intrusion.

Post-change checks require active auditd, SSH and Wazuh, with zero lost audit events and no accumulating backlog. A point-in-time zero backlog is not a performance benchmark. No fresh SCA score increase is claimed; broader syscall-oriented benchmark requirements remain separate.

To roll back, identify the exact added paths from the checkpoint receipt. Remove only this managed rules file and reload with `augenrules --load`; then verify those newly added watches are absent and original rules remain. If the site's generated policy does not reset runtime rules, remove only the exact newly added watches using auditctl and verify again. Never issue a blanket runtime rule deletion or replace unrelated policy. Preserve original watches, including any covering the same path before this deployment.

## Related activation verification

The hypervisor's running kernel matched the first configured GRUB kernel with GRUB_DEFAULT=0, no explicit Proxmox kernel pin and no saved/one-time GRUB entry. This is configuration evidence, not a new boot test or proof of firmware selection. The existing fallback kernels were retained.
