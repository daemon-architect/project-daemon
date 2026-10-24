# Deployment, operations and recovery

## Prerequisites

Use an authorized Enterprise administration session. The controller already needs its native update observer, its policy, SSH/QGA management paths, the passive assessor and its eleven-target `TARGETS` assignment. Python standard-library code is sufficient for the runtime extension. The Debian preflight/transaction worker also requires the distribution's existing `python3-apt`.

Do not install this on Range/Sandbox or configure new credentials. Preserve protected authentication, WG1 management, media egress guards and manual Cerberus/RelayX firmware policy.

## Review and tests

```sh
python3 -m unittest discover -s . -p 'test_*.py' -v
sha256sum /usr/local/sbin/daemon-internet-update-control
```

From this complete component directory on CTRL, run:

```sh
sudo python3 install_observer.py --check
sudo python3 install_observer.py
```

The first command checks eligibility without installing. The installer validates the exact reviewed owner version, takes the existing observer lock, preserves a protected checkpoint, and atomically adds the two helpers and minimal hook. An identical installation is a no-op; unknown owner/helper changes stop for review. It starts no services and creates no timer. The installer is a reproducible wrapper added after the original deployment; its production check is recorded separately from unit tests.

The deployment used an exact original-owner fingerprint and a protected checkpoint. `patch_observer.py` preserves the entire owner except the inserted hook. Review `patch(source)` against the actual owner before installation; stop for an unexpected anchor, existing hook, concurrent source change, missing target inventory or unsupported guest binding. Helpers are `/usr/local/libexec/daemon-library-activation-probe.py` and `/usr/local/libexec/daemon_library_observer.py`. The owner remains `/usr/local/sbin/daemon-internet-update-control`; retain its current mode, policy, service and timer.

The hook calls `observe(remote, cfg['forge_address'])`, publishes `library_activation`, and appends its messages to the existing `issues`. Existing notification and Phoenix publication consume these messages. Do not replace the owner with an old historical copy from another component. Preserve it under `/var/backups/daemon/` before editing and use the existing `/var/lib/daemon/internet-updates/lock` for atomic replacement.

```sh
sudo systemctl start --no-block daemon-internet-update-control.service
sudo systemctl show daemon-internet-update-control.service -p Result -p ExecMainStatus
sudo systemctl show daemon-internet-update-control.timer -p ActiveState -p NextElapseUSecRealtime
```

Expected: successful native observation, eleven current target rows, explicit `activation_required`, `incomplete` or `unavailable` where appropriate. A fresh `no_replaced_target_libraries` result applies only to the named mappings. Inspect Phoenix → Updates → Required attention; confirm local notification delivery. Do not print the complete broader security record or unrelated configuration into an export.

## Exact Debian fix

The worker accepts JSON on standard input: `role` (`git` or `ops`), `backup_checked_at` (current epoch), and `backup` containing `archive_exists`, `completed_log`, and `age_seconds`. Obtain those values through the established hypervisor access from the configured backup destination; do not invent proof. The gate requires a check less than ten minutes old and a completed archive under forty-eight hours old.

```sh
sudo python3 apply_library_fix.py < /root/reviewed-library-fix-input.json
```

This refreshes metadata using native APT, requires the exact signed Debian security candidate, rejects holds, removals and extra dependencies, downloads through native signature/hash validation, then installs only the reviewed package. Protected logs and a package inventory are retained beneath `/var/lib/daemon/security-hardening/library-*`. Stop at any package, origin, health, transaction or authentication mismatch. No forced downgrade or package autoremove is used.

## Verification

Run the existing passive assessment through its native owner:

```sh
sudo systemctl start --no-block daemon-enterprise-vulnerability-monitor.service
sudo systemctl show daemon-enterprise-vulnerability-monitor.service -p Result -p ExecMainStatus
```

Review complete per-host result files for the reported package names; absence from a top-twenty example list is insufficient. Confirm actual service health, authentication, management access and logging after a patch. Wazuh manager-side inventory was subsequently verified for both changed workstations, including agent identity and the patched package version. The manager, indexer and Filebeat were active. The search-index package document itself was not queried by this check. The passive assessor independently read both live package databases.

## Rollback and limits

For the observer extension, verify the current owner/helper hashes against the reviewed manifest before replacing anything. Restore the protected original owner checkpoint; remove only these two newly installed helpers if no successor uses them. Run the existing observer again and verify services, current dashboard evidence and notifications. A concurrent change must be reviewed rather than overwritten.

For package failures, stop the rollout and inspect protected native logs. Use the recent whole-guest archive and the established restore workflow when necessary. This session did not preserve an exact old RPM/DEB set or execute package downgrade/guest restore. Keep current patched boot choices and their tested fallback intact. No automatic reboot is permitted by this component.
