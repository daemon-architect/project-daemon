# Enterprise metadata auditing: verified delivery

> Subsequent October 23 evidence: [sixteen Enterprise syslog sources and ten-host recurring delivery proof](../enterprise-delivery-proof/README.md). This supplements earlier event-specific evidence rather than proving every event type.


Completed 2026-10-21 on Forge, CTRL, MON, LOG, Issuing CA and the Wazuh manager. Installed the missing CTRL audit daemon, added 21 missing configuration watches across the six hosts, and connected existing audit logs to Wazuh on CTRL, MON and Issuing CA. Local audit generation alone had left a gap in central detection.

## Implementation and dependencies

`add_watches.py` runs as root on an enterprise Linux host with auditd and augenrules. It requires active, mutable auditing and rejects an existing managed follow-up file. It adds only missing watches for existing SSH, audit, sudo and account-metadata paths; it does not create absent sudo configuration or change password policies. Existing rules remain. Each watch captures writes and attribute changes, not file contents or blanket filesystem activity.

On CTRL, the package plan was reviewed with `apt-get -s install auditd audispd-plugins`; it installed auditd, audispd-plugins and libauparse0t64 from the configured Debian repository. Installed audit packages were version `1:4.0.2-2+deb13u1`. Installation used `apt-get -y --no-remove install auditd audispd-plugins`, with `DEBIAN_FRONTEND=noninteractive` and `NEEDRESTART_MODE=l`, followed by `systemctl enable --now auditd`. No reboot was performed.

Run `python3 add_watches.py` only after checking free space, current rules, existing collection and role dependencies. The persistent file is `/etc/audit/rules.d/61-daemon-metadata-coverage.rules`, mode 0600. Before-state receipts remain root-only under `/var/lib/daemon/security-hardening`. The script validates loaded rules and restores the previous rule set if loading fails. It intentionally stops on immutable policy rather than bypassing it.

`connect_collector.py` is for hosts with an existing audit log but no local/shared Wazuh audit collector. It backs up ossec.conf, appends an audit-format localfile source, validates with `wazuh-logcollector -t`, then restarts only the Wazuh agent. It restores the configuration on failure. Apply to agents, not the Wazuh manager. The manager already collected its own audit log and required no restart.

## Acceptance

`probe.py` creates an empty, uniquely named hidden file directly under `/etc/ssh`, immediately removes it, and checks the local audit record. It does not alter SSH configuration or restart SSH. The test is a controlled synthetic metadata event, not malicious activity. Correlate its unique filename, host, process and timestamp with manager alerts, requiring `audit.key=ssh-config` and rule 120560. On the manager's Python version, parse Wazuh timestamps with `datetime.strptime(value, '%Y-%m-%dT%H:%M:%S.%f%z')`; older `fromisoformat` implementations reject its offset format.

All six probes reached rule 120560. Observed delivery latency was approximately 0.1–2 seconds. Post-change audit status showed enabled auditing, zero lost events and zero queued backlog on all six hosts; SSH and Wazuh services were active. `verification.json` preserves the bounded results without raw security events or secret material.

No new detection rule was needed: the existing local configuration-change rule already matched these keys. Vendor rules were untouched. The audit watches persist through reboot; existing auditd rotation and storage controls remain. Full software vulnerability remediation and broader SCA policy reconciliation are separate work; this change does not claim the environment is fully hardened.

## Rollback

Remove only the newly created `61-daemon-metadata-coverage.rules` file and reload with `augenrules --load` after reviewing the protected before-state receipt. Do not clear all audit rules. For collection rollback, restore the exact backed-up ossec.conf with its ownership/mode, validate with `wazuh-logcollector -t`, and restart only that agent. Preserve generated logs as evidence. Package removal is not required for policy rollback; review dependencies before considering it.
