# SSH pre-authentication resource limits and unattended update evidence

> **Later acceptance (October 22, Phoenix R63):** The manager package-index gap below was repaired. All 445 manager package identities match across source/database/index after blank-architecture normalization; all twelve inventory counts agree. Earlier outstanding-index statements are historical. [Repair, recurring checks and verification](../inventory-consistency/README.md).

Fresh assessments pass 14 additional controls; scores now range from 52 to 58 percent. This remains partial hardening.

Seven Enterprise hosts now bound unauthenticated SSH connections to `MaxStartups 10:30:60` and a 60-second login grace period. Existing sessions, password/key authentication, root-login policy, forwarding and network rules remain unchanged. This limits unauthenticated resource consumption; it does not establish complete SSH hardening or complete benchmark compliance.

## Implementation and dependencies

[ssh_preauth_limits.py](ssh_preauth_limits.py) applies to the reviewed Debian Enterprise hosts: hypervisor, controller, monitoring, log collector, issuing CA, Git workstation and operations workstation. It requires Python 3, OpenSSH, the `ssh` systemd service and the existing configuration include directory. It refuses unexpected prior limits or an existing managed file. The script records effective settings in a root-only checkpoint, validates syntax and requires the entire effective configuration diff to contain exactly the two intended limits. It reloads SSH and waits for the service to settle; no host reboot is used.

The first LOG attempt failed its guarded acceptance and restored the original settings. A subsequent attempt and independent verification passed. The installer now allows the brief reload transition before asserting stable service health. No failed attempt is counted as deployed acceptance.

Only unauthenticated connections are affected. Random early refusal still begins at 10 concurrent unauthenticated connections with 30 percent probability; the hard ceiling becomes 60 instead of 100. Authentication must complete within 60 seconds instead of 120. Established sessions are unaffected. Sites requiring longer interactive authentication or large connection bursts should review these limits before deployment.

## Installation and acceptance

Retain an authenticated management session and an independent recovery path. Review the host's includes, Match blocks and connection workload first. As root on the intended host:

```sh
/usr/sbin/sshd -t
/usr/sbin/sshd -T | grep -E '^(maxstartups|logingracetime) '
python3 ssh_preauth_limits.py
/usr/sbin/sshd -t
/usr/sbin/sshd -T | grep -E '^(maxstartups|logingracetime) '
systemctl is-active ssh wazuh-agent
```

Expected values are `maxstartups 10:30:60` and `logingracetime 60`. Open a new authorized SSH connection before closing the original session. Deployment verification used fresh management connections for the core five hosts; Git and operations also had independent guest-agent checks and local SSH protocol checks. These are not a claim that every client or per-user Match configuration was tested.

Stop on unexpected effective configuration changes, a missing recovery path, invalid syntax or failed new-access verification. Do not restart application services to validate SSH. Validated Wazuh agents were refreshed for new assessments; assessment results and effective configuration are separate evidence sources. Vendor assessment policies were not edited; any discrepancy between effective settings and a completed assessment requires separate investigation.

## Rollback

The dedicated file is `/etc/ssh/sshd_config.d/00-daemon-preauth-limits.conf`. Checkpoints reside under `/var/lib/daemon/security-hardening/ssh-preauth-*`; inspect the applicable `effective-before.json` and receipt locally. If no later edits depend on this file, remove only that managed file, run `sshd -t`, then `systemctl reload ssh`. Verify the previous effective limits and a new authenticated connection. Preserve every other SSH include and authentication setting.

## Update acceptance and remaining limits

On October 22, the native controller timer triggered a successful five-host update cycle, with healthy receipts for every target and no reboot requirement. Plex and downloader timer timestamps match successful service executions and complete receipts. Media operations has a matching timer trigger, persisted successful systemd completion and complete receipt, but that execution preceded its coordinated reboot; post-activation unattended acceptance remains pending for that owner. An enabled timer alone is not acceptance, and a successful cycle does not prove every package had an available fix.

Wazuh manager, indexer and Filebeat are active. All eleven remote agent IDs appear in package inventory; the manager has 445 locally synchronized package records but remains absent from the package index. This is an unresolved indexing discrepancy, not an empty or healthy inventory. No index or inventory database was deleted to conceal it. Further role-aware configuration remediation and full rebuild acceptance remain open.
