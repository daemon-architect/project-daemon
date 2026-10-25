# Guarded SSH message-authentication hardening

## Deployed scope

On 25 October 2026, MON, LOG and the issuing CA were restricted to:

- `hmac-sha2-512-etm@openssh.com`
- `hmac-sha2-256-etm@openssh.com`
- `umac-128-etm@openssh.com`

Only the effective `macs` setting changed. Password authentication, root-login policy, forwarding, authorized keys, ports and firewall policy were preserved. SSH was reloaded; application services and VMs were not restarted. This is one cryptographic hardening control, not a claim that all host vulnerabilities or benchmark failures are resolved.

## Implementation

[install.py](install.py) creates `/etc/ssh/sshd_config.d/00-daemon-macs.conf`, validates syntax and the complete effective configuration, and permits only a MAC-setting difference. A root-only checkpoint retains the prior effective configuration. A transient systemd timer runs rollback after 120 seconds unless a fresh session accepts the change. Failed installation invokes rollback immediately.

[accept.py](accept.py) must be invoked over a **new SSH connection**. It checks that only the MAC setting changed, records acceptance and cancels the timer. Acceptance is repeatable even after systemd removes the inactive transient timer. The script cannot itself prove that the operator opened a new connection; the deployment procedure must enforce this.

## Deployment procedure

Prerequisites: existing authorized management access, Python 3, systemd, OpenSSH, and an active `ssh.service` or `sshd.service`. Review service dependencies and legacy clients first. The standard drop-in include must be active. Do not apply blindly to network appliances or unrelated hosts.

From the established management source, test a strong MAC with a non-AEAD cipher so the test actually exercises MAC negotiation:

```sh
ssh -o BatchMode=yes -o ConnectTimeout=8 \
  -o Ciphers=aes256-ctr -o MACs=hmac-sha2-256-etm@openssh.com \
  '<AUTHORIZED_USER>@<TARGET_HOST>' true
```

Place the reviewed installer and acceptance script on the target. Retain an existing session, then run:

```sh
sudo python3 install.py
```

Note the printed checkpoint path. Within 120 seconds, use a separate new SSH connection to run:

```sh
sudo python3 accept.py '/var/backups/daemon/ssh-macs-<PRINTED_TIMESTAMP>'
```

If access fails, do not cancel rollback. The rescue timer removes the exact new policy and reloads SSH, provided the policy has not been changed by another operator. An existing policy or unrelated effective difference is a stop condition, not permission to override the guard.

## Verification

All three hosts passed fresh-session checks. A forced `aes256-ctr` plus `hmac-sha2-256-etm@openssh.com` connection succeeded; the same test with `hmac-sha1` failed specifically at MAC negotiation. Forcing a non-AEAD cipher matters: an AEAD cipher could succeed without exercising the requested MAC.

MON's Prometheus readiness endpoint returned HTTP 200 and its service was active. LOG's rsyslog and the issuing CA service were running. Effective configuration comparison confirmed password authentication and all non-MAC settings were unchanged. The first LOG attempt hit a guard and restored the exact prior effective policy; a subsequent guarded attempt and fresh-session validation succeeded. No unexplained configuration difference was accepted.

[Sanitized verification receipt](verification.json). Wazuh benchmark-score refresh is separate and has not been claimed here.

## Manual rollback after acceptance

Confirm the policy file still matches this implementation and no subsequent change depends on it. Remove the checkpoint's `accepted` marker, then execute that checkpoint's `rollback.py` as root. Verify SSH syntax, open a fresh authorized connection and confirm application health. Do not copy checkpoint contents to Git or an export without a new sanitization review.
