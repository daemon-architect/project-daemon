# Issuing CA core-file hardening

The issuing CA already had a zero soft core-file limit, with an unlimited hard limit. This change makes both limits zero and persistent, preventing the service from raising its own limit without additional privilege. It does not claim that core dumps were previously being written, or that an administrator/kernel compromise cannot access process memory.

The inspected host uses a file-based core handler, not a piped systemd-coredump handler. Piped core handlers have different limit semantics; inspect them separately rather than assuming this policy protects every system.

[install.py](install.py) installs the `step-ca.service` drop-in at `/etc/systemd/system/step-ca.service.d/70-no-core-dump.conf`, reloads systemd unit metadata, and applies `(0, 0)` through Linux `prlimit` to the existing main process. It verifies the process identity remains unchanged and checks the CA's HTTPS health endpoint using its trusted root before and after. No CA restart, certificate issuance, key read, account-policy change or logging change is performed.

## Deployment

Prerequisites: the established issuing CA host, `step-ca.service`, Python 3, the existing trusted root at `/etc/step-ca/certs/root_ca.crt`, working internal CA DNS and root with `CAP_SYS_RESOURCE` for rollback. This script deliberately refuses an existing policy or a different initial soft limit. Review a different baseline rather than removing the guard.

```sh
sudo python3 install.py
systemctl show step-ca.service -p MainPID -p LimitCORE -p LimitCORESoft
```

The two limit properties must be zero. The installer prints a root-only checkpoint path containing numeric prior process limits. The live process must also report zero limits; unit metadata alone does not prove enforcement on an already-running process.

## Verification and rollback

[Deployment receipt](verification.json): persistent and live limits zero, verified TLS health, unchanged main PID and no service restart.

To roll back, review the exact drop-in first; remove only this policy, run `systemctl daemon-reload`, and restore the checkpoint's numeric limits with Python `resource.prlimit(pid, resource.RLIMIT_CORE, (soft, hard))`. Before using the saved PID, verify it still equals `systemctl show step-ca.service -p MainPID --value`. If the CA has restarted, inspect the current service before changing its live limits; never apply a saved PID blindly. The installer performs these guarded rollback steps automatically if activation or health validation fails. Keep the root-only checkpoint local.
