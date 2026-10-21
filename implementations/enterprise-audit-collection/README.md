# Forge and LOG audit collection remediation

Deployed 2026-10-21. Auditd was active but had no loaded security watches. Earlier hardening incorrectly required sudo tooling, which these systems do not install. This implementation does not add sudo or change authentication.

`audit_metadata.py` installs twelve existing-path watches per host for identity, SSH, network identity, time configuration and audit configuration. It records writes and attribute changes, not file contents or blanket syscall activity. Persistent rules live at `/etc/audit/rules.d/50-daemon-security.rules`. The worker requires active mutable auditd, root headroom, no existing live rules and a persistent reset directive so rollback is reliable. It saves prior status and rules under a root-only checkpoint, verifies every loaded watch and refuses event loss during deployment.

The dependency review also found no audit-log collector in local or centrally distributed Wazuh configuration. `audit_collect.py` adds the audit-format input for `/var/log/audit/audit.log` to the existing agent configuration, preserving file permissions. It checks for duplicates, saves a private rollback copy, validates with `wazuh-logcollector -t`, then restarts only the Wazuh agent. Failure restores prior configuration and starts the agent again. No application, host or authentication changes are made.

## Deployment and acceptance

Run through existing authorized root access on the intended Linux hosts only:

```sh
python3 audit_metadata.py
python3 audit_collect.py
systemctl is-active auditd wazuh-agent
auditctl -s
auditctl -l
/var/ossec/bin/wazuh-logcollector -t
```

Review actual host prerequisites before execution. The first worker intentionally refuses to overwrite rules or operate on systems with existing live rules. Do not bypass these guards to make it idempotent. The second refuses duplicate inputs. JSON receipts include observed local acceptance. Local collection is not proof of manager ingestion or successful detection; verify the manager separately before making that claim. Agent restart creates a short collection interruption and is performed sequentially across hosts.

For rollback, remove only the newly created managed rules file and run `augenrules --load` after confirming no subsequent rule changes; restore the specific checkpoint copy of ossec.conf and restart wazuh-agent. Private checkpoints must never be exported. Do not publish raw audit logs or agent configurations. Review auditd rotation and resource use during continued operations. No improved compliance score is claimed until the next measured assessment.
