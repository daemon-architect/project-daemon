# Enterprise login notices and human-action audit coverage

> **Later activation acceptance:** Both remaining media guests passed coordinated reboot, service, mount and API checks. Phoenix shows zero confirmed pending reboots. Earlier pending-activation and torrent-check statements below are historical; future unattended execution remains separate. [Acceptance and limits](../media-activation/README.md).

Seven Enterprise hosts gained 48 passed configuration checks across their fresh assessments. Scores rose from 47–53% to 51–57%; this is measured progress, not complete baseline compliance. No policy checks were suppressed or modified.

## Deployed changes

`login_notice.py` replaces revealing console/remote banners with an authorized-access notice and enables the existing SSH Banner facility. It snapshots both files, validates syntax, compares every effective SSH option except Banner, and reloads SSH without restarting sessions. Independent access and agent checks passed. Password authentication, root-login policy, keys and forwarding were unchanged.

`user_action_audit.py` adds human-login auditing for permission changes, denied file access, deletion, mount calls and existing administrative tools. It requires x86-64, UID_MIN=1000, mutable active auditing, no pre-existing overlapping key set and a new dedicated policy file. Both syscall architectures are covered. Unset service login UIDs are excluded. This is intentionally not an audit of every service syscall. All seven hosts retained zero audit loss/backlog at acceptance; future interactive builds can generate more audit volume and must be monitored.

`user_action_detection.py` adds local Wazuh rule 120561 at level 3 for these audit keys. Vendor rules stay unchanged. Positive/negative logtests passed before the manager-only restart. The rule describes activity evidence, not malware. Local log collection alone had not produced alerts; the new rule closed that end-to-end gap.

## Execute only after reviewing each host

On each compatible approved Enterprise host, as root:

```sh
python3 login_notice.py
python3 user_action_audit.py
auditctl -s
auditctl -l
/usr/sbin/sshd -t
systemctl is-active ssh auditd wazuh-agent
```

The scripts refuse existing managed files and unexpected configuration. Do not rerun blindly. Apply `python3 user_action_detection.py` only on the Wazuh manager after verifying the rule ID is unused. The manager restart briefly pauses analysis and retains queues. Validate collector configuration before restarting individual agents for fresh SCA; do not restart production applications to refresh an assessment.

Acceptance used isolated child processes with a human login UID to create, chmod and remove disposable temporary files. The child-only UID attribution did not change real accounts or authentication. Events matched host, PID/time and expected key at the manager. An initial LOG delivery result was missing during refresh; its repeated probe passed after manager readiness. No raw event payloads or identities are published.

## Rollback and dependencies

Root-only checkpoints are under `/var/lib/daemon/security-hardening/login-notice-*`, `user-actions-*` and `user-action-detection-*`.

For login notices, restore only the saved `/etc/issue` and `/etc/issue.net` after checking for newer edits, remove `/etc/ssh/sshd_config.d/00-daemon-login-notice.conf`, validate `sshd -t`, then reload SSH and verify new access. For the audit extension, remove only `/etc/audit/rules.d/64-daemon-user-actions.rules`, load with `augenrules --load`, and compare with the saved rules. Never flush all audit rules. For detection rollback, remove only the new local rule file, validate analysis configuration and restart the manager during a coordinated window; this removes visibility and must be reported as such.

Existing agents collect audit.log; the manager rule, indexing and Phoenix coverage views are downstream dependencies. Authentication and protected management routes were preserved. Scores require fresh completed SCA, not an enabled agent alone. The latest passive package reassessment also reports zero available-fix matches on the seven reviewed Debian hosts after the prior DNS-library patch; unresolved findings without an available fix are not declared absent.

Remaining work includes role-aware controls, broader coverage verification, media activation and complete rebuild acceptance. A reboot of the downloader remains held because its authenticated torrent-idle check is not accepted; no password reset or unsafe reboot was performed to bypass this.
