# Complete Enterprise package-metadata scope

The existing scheduled Trivy assessment now includes Wazuh and the quorum node through their existing restricted observers. Thirteen hosts were assessed successfully. An unavailable observer profile creates a failed host result rather than silently shrinking the roster and reporting eleven healthy hosts.

The new fixed token is `daemon-package-metadata-v1`. It exports only seven OS/package database paths, the running kernel and timestamp. It cannot read application credentials, VM notes, user files or arbitrary paths. The original no-command health protocols remain accepted. There is no shell, new listener, software install, enrollment key or password change.

## Implementation and constraints

| File | Purpose |
|---|---|
| [package_metadata.py](package_metadata.py) | Bounded read-only dpkg/RPM metadata; consistent SQLite RPM snapshot, temporary-directory cleanup |
| [observer_transport.py](observer_transport.py) | Two exact named profiles, private IPv4, strict host-key pinning, explicit identity, root ownership/mode, age and decompression guards |
| [install_receiver.py](install_receiver.py) | Add only the fixed metadata dispatch to an existing root-owned forced receiver; preserve default behavior and checkpoint |
| [observers.example.json](observers.example.json) | Placeholder-only controller bindings; invalid until completed locally |
| [test_transport.py](test_transport.py) | Scope, pinning, missing-profile failure, freshness/path/encoding/decompression limits |
| [Actual assessment source](../../automation/enterprise-security-assurance/vulnerabilities/scheduled_assessment.py) | Both existing eleven-host paths and new two-host restricted paths, active-kernel applicability, retained finding baselines |
| [Selected acceptance](verification.json) | Thirteen accepted hosts, current scope/count reconciliation and no credential changes |

Measured databases required realistic limits: Wazuh RPMDB approximately 96 MB; Argus approximately 167 MB expanded and 86 MB base64. The restricted JSON limit is 48 MiB; legacy fields allow 96 MiB, combined 128 MiB encoded and 256 MiB expanded. Limits are checked rather than removed. The existing service has a 1.5 GiB memory limit, CPU 50%, and 50-minute timeout. This is a serial passive OS-package scan, not an exploit scan or Wi-Fi firmware compliance claim.

## Prerequisites and deployment

Use the existing controller, signed/pinned Trivy engine and a vulnerability database younger than 24 hours, Python 3, OpenSSH, SQLite support on RPM sources, installed project assessment service and kernel-applicability helper. The eleven existing transport bindings, host keys and guest-agent paths remain site-specific prerequisites. The two new paths reuse protected forced observer identities; never substitute an unrestricted key or turn off host-key checking.

On Wazuh (Rocky 9 / Python 3.9) and quorum (Debian / Python 3), copy the reviewed component from this repository, then run the respective command **only if the existing receiver does not already support the token**:

```sh
sudo python3 implementations/enterprise-package-coverage/install_receiver.py wazuh
# On the quorum host instead:
sudo python3 implementations/enterprise-package-coverage/install_receiver.py quorum
```

The installer refuses an existing helper/protocol. Do not change authorized-key restrictions or passwords. Test the original empty-command health response and exact metadata command through the existing controller identity before proceeding. Package contents are large and local-only; validate them programmatically, do not print or export the base64 payload.

On the controller, wait for an inactive assessment service and checkpoint the current script/module/profile before replacing them:

```sh
sudo systemctl is-active daemon-enterprise-vulnerability-monitor.service
# Continue only when inactive. Preserve the previous files in a root-private checkpoint.
sudo install -m 0644 implementations/enterprise-package-coverage/observer_transport.py /usr/local/libexec/daemon_package_observers.py
sudo install -m 0755 implementations/kernel-applicability/kernel_applicability.py /usr/local/libexec/daemon_kernel_applicability.py
sudo install -m 0755 automation/enterprise-security-assurance/vulnerabilities/scheduled_assessment.py /usr/local/sbin/daemon-enterprise-vulnerability-monitor
```

Create `/etc/daemon/enterprise-package-observers.json`, root-owned 0600, using the example and existing **absolute identity and pinned-known-hosts paths**. Profiles must be named exactly `WAZUH` and `QUORUM-01`. Site addresses/credentials remain outside published inputs. Missing/unsafe profiles deliberately fail both expected additions; they do not become a clean result.

```sh
sudo systemctl start --no-block daemon-enterprise-vulnerability-monitor.service
sudo systemctl status daemon-enterprise-vulnerability-monitor.service --no-pager
sudo systemctl list-timers daemon-enterprise-vulnerability-monitor.timer --all
python3 -B -m unittest discover -s implementations/enterprise-package-coverage -p 'test_*.py'
```

Do not create an additional scheduler: the established daily schedule is unchanged. The published service/engine/eleven-source bootstrap remains part of the parent [security assurance implementation](../../automation/enterprise-security-assurance/README.md); this extension is not a claim that all upstream authority has been reconstructed in a clean lab.

Acceptance: both pinned forced identities succeed, both old health responses still succeed, metadata is fresh and within bounds, all thirteen expected hosts appear and have `assessed` results, the scanner artifact/database checks pass, active-kernel applicability is attached, and Phoenix's current software-inventory detail exposes the two new hosts. A received file/working SSH connection alone is insufficient.

The accepted current package total is 95 critical matches across thirteen hosts: previous eleven-host 87, minus two matches after orphan documentation retirement, plus ten from newly covered quorum, and zero from Wazuh. This is a scope/date reconciliation, not a claim of new exploitation or complete remediation. Inactive fallback-kernel matches are distinct from the running fixed kernel. Vendor-held stable-package findings remain for exposure review; unsupported cross-suite replacements were not installed.

## Failure and rollback

Stop on active collection, unsafe ownership/mode, a changed host key, missing/stale databases, a changed engine digest, expanded metadata over budget or failed old health protocol. Do not loosen security bounds or suppress a failed source to make coverage green.

For rollback, wait for the job to finish, restore its exact prior script/module/profile checkpoint, restore each receiver checkpoint only if the current source has no subsequent changes, and run the old health and assessment acceptance again. Keep original finding history. Remove the helper only after the receiver dispatch and controller bindings no longer reference it. No VM reboot or core-service restart is required. Full isolated environment reconstruction and sustained autonomous observation remain parent gates.
