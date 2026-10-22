# Wazuh manager coverage and initial vulnerability acceptance

> **Later acceptance (October 22, Phoenix R63):** The manager package-index gap below was repaired. All 445 manager package identities match across source/database/index after blank-architecture normalization; all twelve inventory counts agree. Earlier outstanding-index statements are historical. [Repair, recurring checks and verification](../inventory-consistency/README.md).

Implemented 2026-10-21. After repairing indexer delivery, all eleven remote agents appeared in inventory, but the manager (000) did not. The installed default explicitly contained `vulnerability-detection.disable_scan_manager=1`. Its local database synchronization was healthy; the omission was a scanning policy, not proof of failed collection.

## Persistent manager coverage

`enable_manager_scan.py` sets `vulnerability-detection.disable_scan_manager=0` in `/var/ossec/etc/local_internal_options.conf`, preserving the vendor defaults. It refuses an unexpected default or an existing override, saves a root-only rollback copy, validates with `wazuh-modulesd -t`, and restarts only wazuh-manager. A failed validation or start restores the prior override. No host reboot, password change or queue deletion occurs. The restart briefly pauses manager analysis.

Acceptance: system and hardware inventory now include twelve IDs, including 000. Manager services and users are also visible. At the recorded checkpoint, the package index still had eleven remote agents and 5,506 documents; manager package indexing was not yet accepted. Do not call all inventory categories complete from the presence of a system document.

## Vulnerability analysis

The formerly empty vulnerability index contains 9,079 records across eleven host IDs, including the manager. The aggregate receipt reports 452 Critical, 4,046 High, 2,025 Medium, 46 Low and 2,510 with unspecified severity. These are package/CVE associations, not distinct exploited vulnerabilities. The indexed data must be assessed against vendor package versions, fixed releases, running kernel and service exposure before remediation. An initial critical sample included kernel findings with a default-status condition. This work does not claim those findings are patched or confirmed exploitable.

## Targeted security-configuration fix

`audit_config_permissions.py` removes excess permissions from root-owned audit configuration files while preserving stricter modes. One manager plugin configuration was mode 0644 and became 0640. Auditd remained active; no restart was needed. The worker excludes symlinks, verifies ownership, saves previous modes and restores them if validation fails. This is direct configuration acceptance, not a claim that the scheduled SCA score has already changed.

## Rebuild, acceptance and rollback

Prerequisites: the established Wazuh manager installation, authorized root access, existing override file, auditd and vendor tools. Review the exact guards before running:

```sh
python3 enable_manager_scan.py
python3 audit_config_permissions.py
systemctl is-active wazuh-manager wazuh-indexer filebeat auditd
/var/ossec/bin/wazuh-modulesd -t
```

Query the inventory system, hardware and package indexes separately, grouping by agent.id. Compare against local agent/database inventory. Query the vulnerability index by agent and severity; a zero count is not sufficient evidence of security. Keep authentication in the established protected store and never export raw credentials or event payloads.

Rollback checkpoints are under `/var/lib/daemon/security-hardening/manager-self-scan-*` and `audit-modes-*`. Restore only the specific saved override after checking for later edits, validate modules and restart the manager. Restore individual file modes from modes-before.json if needed. Returning manager scanning to disabled removes coverage and must be reflected in dashboards; it is not a healthy-state fix.

Reference: [Wazuh manager self-scan design](https://github.com/wazuh/wazuh/issues/22059), [manager inventory visibility](https://github.com/wazuh/wazuh/discussions/38968).
