# Privilege and module audit coverage

> October 23 extension: [three media audit paths plus Enterprise log-delivery automation](../enterprise-delivery-proof/README.md) are accepted separately. The seven-host measurements below retain their original date and scope.


Deployed on Forge, CTRL, MON, LOG, issuing CA, Git and operations hosts on October 22, 2026. These changes capture privilege-changing execution and kernel-module activity; they do not prevent those operations or establish that an event is malicious.

## Implementation and dependencies

`audit_privilege.py` adds a managed rule file with b64/b32 execve comparisons, b64/b32 module syscalls, and an executable watch for kmod. Existing audit rules and authentication remain intact. It requires x86_64, active mutable audit configuration, auditd, augenrules, Python 3 and more than one GiB of audit storage headroom. Existing managed rules or colliding audit keys cause a stop rather than an overwrite. Private checkpoints retain the prior audit status and rules.

The Wazuh agent must already collect `/var/log/audit/audit.log`. `extend_detection_local.py` extends existing local rule 120561 with `user_emulation` and `kernel_modules`. The exact previous key list is a prerequisite; absence or divergence stops the installer. Existing user-action detection from the adjacent implementation is required. Vendor rules are not modified. The installer validates the manager configuration, tests three matching keys and one unrelated negative case, then restarts the manager. It restores the original rule on failure.

## Deployment

Review the local source and current rules before execution. On each eligible host, as root:

```sh
python3 audit_privilege.py
auditctl -s
auditctl -l
systemctl is-active auditd wazuh-agent
```

Do not run on an immutable audit configuration or a host outside the reviewed scope. On the Wazuh manager, after confirming the existing local rule dependency:

```sh
python3 extend_detection_local.py
/var/ossec/bin/wazuh-analysisd -t
systemctl is-active wazuh-manager
```

Run `python3 probe_audit_local.py` on an enrolled host. It sets the login audit identifier only on a disposable child and invokes `kmod --version`; it never changes modules. The result includes the process ID and start time for precise correlation. Keep these operational receipts local. Confirm the event in manager alerts and the search index by agent ID, exact process ID, audit key and timestamp. A local audit event alone is insufficient acceptance.

## Measured acceptance and limits

All seven probes produced local events, manager alerts under rule 120561, and indexed events. Manager-recorded latency ranged from 0.381 to 1.588 seconds. Every probe host reported zero audit losses and an empty backlog at observation. Index queries reported no failed shards or partial result. These are controlled checks, not proof of continuous lossless delivery or complete Enterprise coverage.

Fresh vendor SCA scores remain 52–58 percent; no score improvement is claimed. Control 33254 requires a spelling/order that differs from auditctl's normalized output (`uid!=euid` and `auid!=-1`), despite the equivalent installed rule. Control 33271 also remains failed and needs further assessment-engine diagnosis. Both are retained as failed in the vendor assessment. The policy was not weakened, checks were not suppressed, and a working event path is not a substitute for all policy requirements.

Added syscall auditing can increase log volume. Existing rotation, forwarding and retention remain dependencies. Monitor audit backlog/loss, disk space, Wazuh queues and search latency. Authentication, firewall, file permissions, networking, kernel loading privileges and existing management paths are unchanged by this batch.

## Rollback

On an affected host, remove only `/etc/audit/rules.d/65-daemon-privilege-module.rules`, run `augenrules --load`, and verify the pre-change rule set against the private checkpoint. Never flush all audit rules. On the manager, restore the exact prior local rule file from the checkpoint printed by its installer, validate with `wazuh-analysisd -t`, then restart `wazuh-manager`. Preserve alert history and event queues. Reassess after rollback; removing these rules removes the new visibility.

## Rebuild inventory extension

`enterprise-platforms.json` records current OS, kernel, CPU, visible memory and non-serial hardware identifiers for fifteen Enterprise systems, including two NAS appliances, the firewall, hypervisor and application/security guests. `collect_core_platform.py` is the Linux collector. Appliance-specific version collection was read-only. The NAS base distribution is not its appliance release: consult `platform_versions.platform` for the supported TrueNAS version. Guest-visible memory is not a hypervisor allocation contract. Switch data and full dependency/resource mappings remain separate evidence needs. This inventory does not claim a clean-room rebuild has passed.
