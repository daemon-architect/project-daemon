# Freshness guardian: rebuild and bounded recovery

The guardian checks whether Phoenix's producer evidence is current and whether its schedules work. It requests only fixed collector refreshes. This package supplies the actual current worker, policy, 21-contract registry, shared classifier, units/drop-ins, fresh placement, known-source migration, executable native acceptance, tests and rollback.

[Worker](freshness_guardian.py) · [Policy/durable budget](freshness_policy.py) · [Registry](monitoring_contracts.py) · [Fresh installer](install.py) · [Existing-source upgrade](upgrade_existing.py) · [Native acceptance CLI](accept_native.py) · [Source pins](SOURCE-MANIFEST.json) · [Tests](test_guardian.py) · [Dated evidence](verification.json)

## What changed and why

The previous recovery path called `systemctl enable --now` when a fixed source had stale evidence. It could re-enable a disabled timer, or refresh a collector whose timer an operator had stopped. The inspected production checks were healthy; this source review does not claim an actual past operator hold was overridden.

Recovery now holds disabled/masked, inactive/stopped and unverified schedules. It supports deliberately enabled and runtime-enabled schedules, repairs an enabled failed/stranded timer within budget, and never changes enable policy. A paused or observe-only guardian cannot submit recovery. Fresh application/restore findings stay findings; original integrity reviews are preserved, including during unrelated schedule failure. Unknown JSON shapes become missing evidence for that source, allowing other checks to proceed. They are not silently made healthy.

The shared per-producer budget remains at most 3 attempts in 24 hours and a 15-minute cooldown. Aliased views share one budget. Reservation is flushed/fsynced before submission. Malformed/unsafe/future-dated budget state fails closed before inspecting or queuing work and remains in place. Atomic private temporary files, file/directory fsync and replacement protect both budget and observation writes. A pre-replacement file-sync failure retains the old value. A later directory-sync failure still fails the run; it does not establish durable success. No corrupt history is erased to obtain a pass.

## Scope and authority

The recovered current registry has 20 producer views plus watchdog supervision: 21 contracts served by 18 distinct producer units. Functional and restore-assurance views were already present in production; copying their actual registry is not new monitoring coverage. The [unattended observer](../automation/README.md) and [functional producer](../functional/README.md) remain separate sources. Appliance/host identity, scan coverage and end-to-end application acceptance retain their own evidence.

The guardian can start a fixed allowlisted collector or rearm an eligible enabled timer. It never powers guests, reboots systems, restarts applications/agents, accepts integrity baselines or changes authentication. One fixed producer is the update-readiness coordinator, which can write short-lived permits only after its own existing recovery/maintenance checks. That refresh is not an unconditional permission to install software. Cerberus/RelayX firmware policy remains manual.

The service remains privileged for local manager queries and fixed recovery requests. Root D-Bus authority is not removed by this sandbox; the unit allowlist is enforced by reviewed protected code. The new [sandbox](units/daemon-coverage-freshness.service.d/95-guardian-sandbox.conf) adds no-new-privileges, private temporary/devices, hidden home directories, a read-only filesystem with only the existing two state directories writable, and local sockets only. It does not constrain the separate producer services started by PID1 or claim full mandatory D-Bus method restriction.

## Prerequisites and placement

Use a prepared Debian 13 amd64 controller with Python 3.13, systemd, `systemctl`, `systemd-run`, `systemd-analyze` and `logger`. All code uses the standard library. Native proof ran with 256 MiB and a 120-second deadline; the unchanged production deadline is 120 seconds. Actual producer applications, credentials, trusted delivery, source files, the [watchdog bootstrap](../watchdog/README.md) and remaining complete exporter provisioning are separate dependencies. No credential value is read or copied by placement.

| Artifact | Path/boundary |
|---|---|
| Worker | `/usr/local/sbin/daemon-coverage-freshness`, root 0700 |
| Policy helper | `/usr/local/lib/daemon/freshness_policy.py`, protected code |
| Shared registry/classifier | `/usr/local/lib/daemon/monitoring_contracts.py` and `automation_outcomes.py`; exact source pins, shared consumers retained |
| Private profile | `/etc/daemon/coverage-freshness.json`, root 0600; [template](settings.example.json) |
| Global maintenance hold | `/etc/daemon/coverage-freshness.pause`; existing path/behavior |
| Output | `/opt/daemon/state/phoenix/coverage-freshness-current.json`; producer timestamps remain original |
| Budget and lock | `/var/lib/daemon/coverage-freshness`, root 0700; existing budget is never seeded from a healthy snapshot |
| Native schedule | [Base](units/daemon-coverage-freshness.timer), [historical completion drop-in](units/daemon-coverage-freshness.timer.d/70-completion-schedule.conf), [effective minute calendar](units/daemon-coverage-freshness.timer.d/90-reliable-calendar.conf) |

The base unit and calendar are unchanged. Current producer data is read from the explicitly configured local directory; output/private paths resolve from the installed `usr/local/sbin` prefix. There is no operations-workspace or production-library import fallback in a fresh prefix. The [shared classifier](../../../monitoring/collector-autonomy/source/automation_outcomes.py) is copied from its canonical Git source. Keep the complete checkout: this directory alone omits that explicit shared input.

## Fresh installation

After the [base Phoenix build](../../README.md) and corresponding read-only producer installations, use the complete reviewed checkout:

```sh
set -e
python3 -B -m unittest discover -s implementations/phoenix-clean-install/providers/freshness -p 'test_*.py'
cd implementations/phoenix-clean-install/providers/freshness
umask 077
install -d -m 0700 /root/phoenix-provision
cp settings.example.json /root/phoenix-provision/guardian.json
chmod 0600 /root/phoenix-provision/guardian.json
```

Set the actual protected producer-state directory locally. Keep `mode` as `observe`. Unresolved placeholders or unsafe metadata stop placement. The installer refuses an existing guardian/profile/evidence, permits only exact protected shared-source reuse and enables no service itself.

```sh
sudo python3 install.py --profile /root/phoenix-provision/guardian.json --reader-group phoenix-web
sudo systemd-analyze verify /etc/systemd/system/daemon-coverage-freshness.service /etc/systemd/system/daemon-coverage-freshness.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-coverage-freshness.service
sudo systemctl enable --now daemon-coverage-freshness.timer
systemctl show daemon-coverage-freshness.service -p Result -p ExecMainStatus -p NoNewPrivileges -p ProtectSystem -p RestrictAddressFamilies
systemctl show daemon-coverage-freshness.timer -p ActiveState -p NextElapseUSecRealtime
```

`phoenix-web` must already exist for the optional reader group; it applies only when creating a new output directory. Existing base ownership/ACLs are retained. Omit it for a root-only standalone component. Missing producers remain missing; observe mode cannot enable/start/restart them. Root history remains private and unseeded. This does not reconstruct the upstream sources or independent watchdog merely by writing a current guardian snapshot; use the [separate watchdog build](../watchdog/README.md).

## Reproduce native acceptance from Git

The acceptance CLI needs root and already-current trusted producer evidence. It uses an empty component prefix and real source/systemd reads behind a no-production-control barrier. For recovery cases it creates only owned volatile service/timer fixtures under `/run`, with a synthetic isolated registry. Both source and fixture control scope are checked. Production collectors are never stopped or deliberately failed.

```sh
umask 077
sudo python3 accept_native.py --input-state-dir /opt/daemon/state/phoenix > /root/guardian-acceptance.json
```

Expected: two healthy live 21-contract observations with zero controls; disabled and stopped schedules held; exactly one owned collector refresh; its subsequently fresh result; shared cooldown/daily limit; corrupt budget refused without rewriting it; fixture units and owned prefix removed. The script derives the existing security-finding count from the actual input observer; it does not require those findings to disappear. An explicit `--expected-findings` can verify an independently established count. The result contains aggregate proof only, not raw inputs, profile data or source addresses; review it before any publication.

A packaging candidate initially failed in the owned proof wrapper before publication. Embedded-script syntax and the standalone entrypoint were corrected and the full native procedure passed. The published CLI has no private transport/helper dependency. 32 policy tests plus an embedded-wrapper compile regression are provided. Failed proofs retain protected local diagnostics while attempting owned runtime-unit cleanup. Do not mistake a temporary fixture registry or a fresh directory on the existing controller for fresh-OS/whole-environment rebuilding, actual production recovery-failure injection or isolated candidate-watchdog acceptance.

Only after each required producer and its authority is independently accepted, the operator may change the private profile to `recover` atomically. From this directory:

```sh
sudo python3 - <<'PYCODE'
from pathlib import Path
from freshness_policy import load_profile,atomic_json
path=Path('/etc/daemon/coverage-freshness.json')
profile=load_profile(path)
profile['mode']='recover'
atomic_json(path,profile,0o600)
PYCODE
```

The next minute cycle loads it; no application/timer restart is required. The global pause and deliberately disabled/stopped schedules remain held. For a deliberate collector hold, disable/stop its timer through the existing authorized process or use the global maintenance marker. This new policy does not interpret missing/disabled deployment as authority to enable it.

## Existing matching deployment

```sh
sudo python3 upgrade_existing.py
```

The upgrader requires the recorded old worker, exact current shared modules/base units/calendar and protected metadata. It preserves the recovery budget and checkpoints the worker/metadata. Support and a private `recover` profile are installed first, then the worker; only the new sandbox needs a manager reload. No application or timer restart is submitted. An interrupted support-file installation resumes only if those files match the exact reviewed source/default profile; unknown content stops. Already-current source validates policy/history and returns without changes. Unknown sandbox definitions also stop rather than being overwritten.

## Verify and operate

A normal native cycle must report the expected 22 contracts, current original producer times, correct findings/expected-offline distinctions and no unexpected queued refresh. Review the action behind attention. Queue submission is not fresh-evidence success. Check effective sandbox properties and future calendar deadline; verify independent observer/application results, not just the guardian's process exit code.

```sh
systemctl show daemon-coverage-freshness.service -p Result -p ExecMainStatus -p NoNewPrivileges -p PrivateDevices -p ProtectHome -p ProtectSystem -p RestrictAddressFamilies -p ReadWritePaths
systemctl show daemon-coverage-freshness.timer -p ActiveState -p NextElapseUSecRealtime
```

The actual dated migration had 21 healthy freshness contracts, three retained integrity findings and 39 functional passes, with no workflow failures/unavailable hosts. The production budget was unchanged by installation. Source and sandbox were verified through later ordinary cycles. The seven-day observer target remained 604,800 seconds and was not met; no counter/baseline was reset. The independent watchdog/metrics registry remains byte-for-byte unchanged. Fresh OS, other producers/authority, whole-environment reconstruction, security provenance and sustained unattended acceptance stay separate unfinished gates under the [existing plan](../../../../docs/runbooks/autonomy-acceptance.md).

## Failure and rollback

Unsafe/malformed profile/history, invalid source hashes, unknown existing definitions, reserve/file-sync failure or failed unit validation are stops. Do not erase recovery history, substitute a permissive source digest, lift an operator hold or clear a security baseline. If a producer remains stale after the bounded allowance, its underlying owner needs remediation; repeated refreshes are not acceptance.

For a fresh failed candidate, remove only that owned prefix after its own transient services are inactive. Never remove the production state tree or shared credential inputs. The standalone proof automatically removes successful owned resources; failure receipts and source directories remain local until reviewed.

For live rollback, disable only the guardian timer and let its short cycle finish. Restore `worker` from the returned private checkpoint with its recorded original mode 0700/root:root and verify old digest `bfc99608d451e4f84f029c2e87e55983ba46ce4a5bc3512e43b0a7b2265f9728`. Remove only this release's matching policy helper/profile and sandbox drop-in, then daemon-reload and re-enable/start that timer. Preserve original base/calendar, shared registry/classifier, budgets, snapshots and maintenance marker. The restored older source again has its former enable-policy and write behavior; prefer correcting the current source when possible. No whole-controller, SSH, application, firewall or credential restoration is authorized by this procedure.

## Later November 4 registry extension

[Registered host liveness](../../../monitoring/host-liveness/README.md) adds the twenty-second contract. Its existing parent schedule is respected, but its bounded recovery target is a separate read-only oneshot; the broad control-cycle action pipeline is never started or rearmed by this retry. A fresh coherent failure stays attention with per-host reasons, malformed counts/rows are rejected, and the healthy row reports 8 of 8 registered reachability checks separately from application/security. The current policy has 41 regression tests; earlier 21-contract/33-test/native receipts above remain historical. Global maintenance and shared cooldown/day budgets are unchanged. The narrow migration, native deployment/MON proof and rollback live with that component.
