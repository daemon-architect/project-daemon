# Enterprise identity auditing and DNS-library remediation

Implemented 2026-10-21. Seven Enterprise Debian hosts received 38 missing bounded audit watches. All seven now pass the identity-change control, and controlled metadata events reached the Wazuh manager. Overall configuration scores remain 47–53%; this is not a completed compliance assessment.

## Implementation and execution

`identity_policy_audit.py` requires root, active mutable auditd and existing reviewed paths. Run `sudo python3 identity_policy_audit.py` once per approved host. It skips absent paths and existing watches, creates a dedicated mode-0600 policy, loads it and checks coverage. It does not alter authentication contents. It refuses to overwrite its policy. Check `auditctl -s`, `auditctl -l`, Wazuh agent health and a fresh configuration assessment afterward. Audit both local collection and manager delivery; a local watch alone is insufficient.

Rollback: remove only `/etc/audit/rules.d/63-daemon-identity-policy.rules` created by this installer, run `sudo augenrules --load`, and compare with the root-only checkpoint under `/var/lib/daemon/security-hardening/identity-policy-*`. Do not remove pre-existing rules.

`apply_bind_fixes.py` is the exact one-time targeted Debian package change. Refresh authorized repository metadata first with `sudo apt-get update`; review repository authentication results and simulation. Run `sudo python3 apply_bind_fixes.py` only where the recorded installed packages and vendor fix apply. It refuses an active named server, unexpected package selection or removals. It verifies installed versions and SSH afterward. This script deliberately fails if the transaction is no longer the reviewed one; it is not a generic perpetual updater.

Package rollback requires a reviewed previously installed signed package version or tested recovery copy. The script records prior versions but does not claim to retain the package payloads. Do not downgrade security fixes automatically. No host reboot was performed by either installer.

## Acceptance and remaining limitations

See verification.json for measured before/after scores. Authentication methods and management access were preserved. AppArmor watches are present but its benchmark check still fails; network checks reference a network manager absent from these systems. Do not manufacture paths or suppress checks to obtain a score. Partitioning, access policy, audit retention and remaining failed controls require role-specific review. Subsequent passive reassessment completed with zero available-fix matches on all seven reviewed Debian hosts. Other findings remain; see [later hardening and evidence](../user-action-hardening/README.md).
