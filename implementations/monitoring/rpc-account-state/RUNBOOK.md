# Deploy, verify and reverse the account-state rule

[Component](README.md) · [Source manifest](source-index.json) · [Acceptance](acceptance.json)

## Scope and prerequisites

This is a narrow upgrade for the three established media hosts, not a host installer or general account repair tool. Use the existing authorized root management path; keep connection values and secrets outside Git. Required existing runtime: Rocky Linux 10.2, Python 3.12.15, `rpcbind`, `shadow-utils`, `systemd-tmpfiles`, RPM tools, `findmnt`, SELinux utilities and the existing AIDE database `/var/lib/aide/aide.daemon.db.gz`. No new dependency is installed. Native services, storage mounts and playback remain running.

Review the published source/hash manifest and run these tests from this component directory:

```sh
python3 -B -m unittest discover -s source -p 'test_*.py' -q
```

The eight tests verify exact identity/types, locked/noninteractive state, local storage and safe parents, inactive RPC units, non-overwrite behavior and idempotence. Stop for different IDs, operating system, unknown existing directory/rule or unverified management identity. Do not modify the account to force these preconditions to pass.

## Exact application on each approved media host

Transfer only the reviewed `source/rpc_state.py` through the established protected management path. Run from a root-only staging directory on the target:

```sh
sudo python3 -B rpc_state.py
sudo python3 -B rpc_state.py --apply
sudo python3 -B rpc_state.py --apply
```

The first command is a read-only plan. The second must report `reconciled`, `pwck_exit: 0`, unchanged baseline/account/activation flags and a private checkpoint. A repeated application must report `compliant` with `changes_needed: false`. Preserve the receipt. The provisioner writes its own exact reviewed rule; do not separately install a conflicting rule first. It hashes the custom AIDE database before/after, creates the rule atomically without replacing an existing file, uses native tmpfiles and verifies the SELinux label. Failure leaves the partial state visible; do not keep retrying without inspecting the named condition.

## Native and downstream acceptance

```sh
sudo systemd-tmpfiles --create --prefix=/var/lib/rpcbind /etc/tmpfiles.d/daemon-rpcbind-state.conf
sudo matchpathcon -V /var/lib/rpcbind
sudo pwck -r
sudo stat -c '%a %u %g' /var/lib/rpcbind
sudo systemctl show rpcbind.service rpcbind.socket -p ActiveState -p UnitFileState
sudo systemctl show systemd-tmpfiles-setup.service -p ActiveState -p Result
sudo systemctl start daemon-integrity-triage.service
sudo systemctl show daemon-integrity-triage.service -p Result -p ExecMainStatus
sudo systemctl list-timers daemon-integrity-triage.timer
```

Expected: directory `700 32 32`; account check exit zero; native label check passes; both RPC units inactive and disabled; tmpfiles boot setup successful; triage success/exit zero; existing daily timer enabled and active. Read `triage-current.json` locally: `validation.checks` must show passed `accounts`, `groups`, `selinux` and zero account warnings. Keep raw account/path output and complete private receipts inside the lab.

On the controller, refresh the existing observer once if an immediate view is required:

```sh
sudo systemctl start daemon-autonomy-observer.service
sudo systemctl show daemon-autonomy-observer.service -p Result -p ExecMainStatus
sudo systemctl list-timers daemon-autonomy-observer.timer
```

Also inspect a later real scheduled cycle. Phoenix → Assets → Security coverage → Unattended operation must show the three passed account checks, current dates, workflow health separately from the three retained AIDE findings, and passed applicable nginx checks. Independent MON must still represent 19 sources with healthy freshness/recovery rules and the integrity warning intact. Do not consider a single browser refresh evidence of future scheduled operation. No UI code/release change is needed; R69.6 already renders these results.

## Stop conditions and rollback

Stop for unexpected existing content/ownership/permissions, enabled RPC, network storage, missing or changed AIDE database, invalid label, account/authentication drift, native unit failure, bad receipt or unavailable downstream evidence. Do not relax a sandbox, enable RPC, delete populated state or accept/reset an AIDE baseline.

Inspect the private `/var/backups/daemon/rpc-state-*` receipt to establish that this operation created the directory and rule. If both were absent before, rollback can remove only the unchanged rule and still-empty matching directory. The code below refuses unknown or populated state and changes no account/service:

```sh
sudo python3 - <<'PY_ROLLBACK'
import os, pathlib, stat
assert os.geteuid() == 0
rule = pathlib.Path('/etc/tmpfiles.d/daemon-rpcbind-state.conf')
state = pathlib.Path('/var/lib/rpcbind')
expected = '# Local RPC account state; does not enable rpcbind or its socket.\nd /var/lib/rpcbind 0700 rpc rpc - -\n'
r = rule.lstat(); s = state.lstat()
assert stat.S_ISREG(r.st_mode) and r.st_uid == 0 and not r.st_mode & 0o022
assert rule.read_text() == expected
assert stat.S_ISDIR(s.st_mode) and (s.st_uid, s.st_gid, stat.S_IMODE(s.st_mode)) == (32, 32, 0o700)
assert not any(state.iterdir()), 'STOP: state directory contains data'
state.rmdir()
rule.unlink()
print('Removed only the reviewed empty directory and its unchanged local rule.')
PY_ROLLBACK
```

Re-run native account/triage checks and the existing observer after rollback; the original missing-home warning should return, not be concealed. If either object existed before this operation, preserve it and follow that checkpoint instead. No host reboot or service restart is required for application or reversal. Boot-time recreation uses established systemd behavior; actual cold-boot acceptance remains untested in this change.
