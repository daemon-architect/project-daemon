# Runtime activation, audit evidence and delivery acceptance

This is a dated maintenance implementation, not an unattended reboot policy. Read README and the current receipts before reuse. Existing state, host identities and transport authorization must be reviewed again.

## Dependency and authorization boundaries

Forge hosts the management controller and operations session. Restarting a guest in place does not replace its host QEMU process. Activating a replaced QEMU library requires a graceful shutdown/start or an independently reviewed migration. The worker excludes the operations guest hosting this session and puts the controller last. It checks fresh backup metadata, idle hypervisor tasks, running/unlocked guests, existing active services, and media maintenance gates. Backup metadata is not restore acceptance. It stops on failure and never requests force-stop.

The one-shot worker reads `/var/lib/daemon/library-guest-activation/config.json`. Its `addresses` object contains locally reviewed `ctrl`, `ca`, `log`, `argus`, `media` and `download` destinations. Populate this file inside the lab; it is deliberately not exported. Existing pinned SSH access and a locally installed authorized console helper are prerequisites. The helper and its credentials are not supplied here. Wazuh and media QGA command restrictions remain unchanged. Do not substitute a more permissive transport to make checks pass.

Review source and role mapping before using this native command form on Forge:

```sh
# Root-owned worker/config/helper, directory 0700, configuration 0600.
# Requires an independently approved maintenance window and dependency review.
python3 -m py_compile /var/lib/daemon/library-guest-activation/worker.py
systemd-run --unit=daemon-library-guest-activation-reviewed \
  --property=RuntimeMaxSec=7200 \
  /usr/bin/python3 /var/lib/daemon/library-guest-activation/worker.py
# Inspect status locally; do not export raw infrastructure configurations.
python3 -m json.tool /var/lib/daemon/library-guest-activation/status.json
```

Do not rerun a stopped batch blindly. Preserve its checkpoint and receipt, diagnose the specific gate, verify already accepted guests, and use a new reviewed transient unit. Existing completed records prevent repeat maintenance; an actual regression stops the worker. During shutdown/start the finally block attempts to bring a stopped guest back up. Hardware/storage failure can still prevent recovery: this is a safety guard, not a guarantee.

Acceptance: changed boot identity and QEMU PID, no deleted Brotli decoder mappings, all previously active listed services restored, and Security Onion native `so-status` success. Follow with real application endpoints, storage/mount and logging checks. Required service lists and phase details must be retained in the local receipt. No rollback to a vulnerable library is prescribed. Service or guest recovery uses existing supported backups only through a separately reviewed recovery plan.

## Protected sudo logging

On the Debian Git/operations workstations, `sudo_logging.py` creates only three new managed files and a root-readable command log. It refuses preexisting target files, immutable audit policy, invalid sudo configuration, missing rotation support, or missing required services. Account/authentication files are hashed before/after. Existing password policies remain unchanged.

Prerequisites: root, active SSH/auditd/Wazuh agent/logrotate timer, trusted native logrotate installation, and writable audit configuration. Native logrotate 3.22.0-1 was installed only where absent after exact-package simulation; do not pin that historical version indefinitely.

```sh
# On an eligible workstation after reviewing prerequisites and current state:
python3 sudo_logging.py
visudo -c
logrotate --debug /etc/logrotate.d/daemon-sudo-command-log
sudo -n /usr/bin/true
```

The last command is a harmless delivery probe. Rotation keeps seven generations, rotates daily or at the configured size when the native job runs, and compresses older generations. This is not a hard disk-usage cap. Sensitive command arguments may occur in operational logs: preserve root-only access, protected collectors and the outbound sanitization policy. Never put passwords on command lines.

On the Wazuh manager, `extend_sudo_detection.py` changes only the exact reviewed predecessor in the existing local rule. It adds `sudo_log_file` to rule 120561, preserves vendor rules and all earlier keys, runs native syntax and positive/negative logtests, then restarts only the manager. Its protected checkpoint restores the original rule on validation failure. The local rule is a prerequisite: the script deliberately refuses an unknown predecessor or repeat deployment.

```sh
# Wazuh manager, after arranging the brief manager restart:
python3 extend_sudo_detection.py
```

Verify a real workstation probe at local audit log, manager alert and indexed document. A synthetic logtest alone is insufficient. The acceptance query uses existing protected mTLS files locally with normal certificate and hostname verification. No client private key or event body is exported.

Rollback: restore the manager rule from its recorded checkpoint and validate/restart the manager. For workstation rollback remove only these managed drop-ins after checking their content; remove their active audit watch with `auditctl -W /var/log/sudo.log -p wa -k sudo_log_file`. Preserve the command log as forensic evidence. Do not remove shared audit or rotation packages.

## Delivery indexing grace

`aggregate.py` is the existing controller collector with a narrow clarification: an empty, complete, source-specific result younger than 120 seconds stays pending. It never becomes verified without matching indexed evidence. Partial queries, identity mismatch, unavailable queries, expired evidence and clock reversal still fail. No new restart or agent-repair action was added. Existing collection is five minutes plus jitter; test messages occur every fifteen minutes and expire after thirty minutes.

Deployment: back up `/usr/local/sbin/daemon-coverage-receipts`, compare its reviewed predecessor hash, install the compiled candidate atomically with the existing owner/mode, run the native `daemon-coverage-receipts.service`, and verify the resulting state. Restore the previous collector atomically on failure. Do not run parallel writers or change the native timer merely to make an acceptance result green.

## Tests and restore work

```sh
python3 -m unittest discover -s . -p 'test_*.py'
```

The companion [restore runbook](RESTORE-RUNBOOK.md) provides exact native command forms, isolation checks, stop conditions and acceptance limits. Full environment bootstrap and isolated rebuild acceptance remain separate unfinished work.
