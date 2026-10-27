# Persistent maintenance holds after a controller boot

The original October 27 08:15 Eastern sequence stopped after Forge-02 did not return. Later live kernel boot timestamps show Forge-01 booted at 14:41:39 Eastern and the controller at 14:44:29. The cause of those later boots has not been established; they are separate observations, not evidence that the original coordinator completed.

The controller started its enabled timers at 14:45:29. The recovery worker previously reported five schedules as held without stopping or inspecting them. That was a real enforcement and reporting defect. An active update timer is not proof that an installation occurred; its own worker gates still apply. No claim of an unsafe installation is made.

## What changed

The existing two-minute recovery worker now synchronizes the actual schedule plan. A held timer receives a run-specific root-owned marker and an owned drop-in containing a `ConditionPathExists` condition. Its trigger is stopped. The marker and override persist through boot. The worker verifies the inactive state and records each actual held result. It never stops the associated service, changes enable/disable policy, reboots, modifies networking or reduces quorum.

On release, it removes only its exact owned override and marker, reloads unit definitions and starts only an originally enabled timer. A separately disabled timer remains disabled. Unknown units, conflicting plans, foreign overrides, symlinks or markers are rejected before mutation. Full cluster readiness still requires both nodes, three quorum votes, the existing NAS/mount/guest checks and core host-service/package readiness. Recovery is serialized locally. Original failure/boot receipts remain historical.

Current held schedules: Internet update control, Enterprise update cycle, Threadfin updates, hypervisor updates and Forge-02 configuration backup. Ten original safe backup/archive/metadata schedules remain restored. This is a run-specific recovery repair, not a permanent restriction on normal Enterprise patching or a new automatic appliance firmware policy.

## Runtime and prerequisites

Run on the established daemon-ops controller as `operator`, with Python 3 standard library, the existing `tls_logging` trusted transport and `environment-restart-20261020/restart_nas.py`, original October 27 checkpoints, and existing authorized root access to the live hosts. Each target already requires systemd and the named service/timer units. This patch is not a clean installation of those dependencies. Management addresses are site inputs, not embedded in this source.

## Deployment

Preserve the current worker before replacement. Install these reviewed files beside the existing worker under `/home/operator/daemon-ops/environment-restart-20261027/`: `resume_automation.py`, `persistent_timer_holds.py`, `test_resume_automation.py`, and `test_persistent_timer_holds.py`. Do not replace checkpoint files or keys from Git.

```bash
cd /home/operator/daemon-ops/environment-restart-20261027
# Use a reviewed checkout already transferred through the established private workflow.
DAEMON_SOURCE='/path/to/reviewed/project-daemon'
cp -p resume_automation.py resume_automation.pre-persistent-holds.py
install -m 0600 "$DAEMON_SOURCE/assessments/full-infrastructure-restart/2026-10-27/persistent_timer_holds.py" .
install -m 0600 "$DAEMON_SOURCE/assessments/full-infrastructure-restart/2026-10-27/test_persistent_timer_holds.py" .
install -m 0700 "$DAEMON_SOURCE/assessments/full-infrastructure-restart/2026-10-27/resume_automation.py" resume_automation.new
mv resume_automation.new resume_automation.py
python3 -m unittest -v test_resume_automation test_persistent_timer_holds
# Supply the already configured private management address through the existing unit environment.
# No application service restart is needed; the existing recovery timer reads the next worker version.
systemctl show daemon-reboot-schedule-recovery-20261027.service -p Result -p ExecMainStatus -p ExecMainStartTimestamp
python3 - <<'CHECK'
import json,pathlib
v=json.loads(pathlib.Path('automation-recovery.json').read_text())
print(v['state'])
for host, data in v['hosts'].items():
    print(host, data.get('held_verified', []))
CHECK
```

Expected while Forge-02 is unavailable: `waiting_for_forge02`, ten resumed schedules and five verified inactive timer holds. Read-only acceptance on the controller:

```bash
for timer in daemon-internet-update-control daemon-enterprise-update-cycle daemon-threadfin-update daemon-hypervisor-updates daemon-forge02-config-backup; do
  systemctl show "$timer.timer" -p ActiveState -p UnitFileState -p DropInPaths -p NextElapseUSecRealtime
  sudo cat "/etc/systemd/system/$timer.timer.d/91-reboot-recovery-hold-20261027.conf"
  sudo test -f "/var/lib/daemon/environment-restart-20261027/schedule-holds/$timer.timer"
done
```

Expected: inactive, originally enabled, owned override loaded, persistent marker present and no future deadline. Existing observer calendars and safe backup schedules are separate. Stop on foreign files, missing original checkpoints, inconsistent inventory or mount identities, inaccessible hosts, or failed unit operations. Do not infer a successful backup from an armed timer or from a generic service result.

## Acceptance and limits

Twenty component tests passed. Native read-only inspection verified all five inactive timers, loaded overrides, root-owned markers and unchanged enabled policy. A later automatic recovery invocation independently reported all five verified holds. All twelve existing bounded service probes passed at 21:37:58 UTC. Read the dated receipts in this directory.

A proposed live start test of the hypervisor-update timer was rejected by automatic approval review because a faulty guard could launch installation work. It was not executed. No new cold boot or live automatic release was tested. These receipts do not prove client playback, full log ingestion, backup restore, complete security acceptance or the cause of the later boots. Full infrastructure reboot acceptance remains incomplete.

## Rollback and recovery

Keep the current persistent holds until full readiness is verified. Reverting only the worker while leaving markers/overrides in place safely preserves the holds but prevents automatic release. Do not remove those files to force updates through a degraded-cluster check. After an authorized decision to resume and verification of the same full-health prerequisites, the current worker normally removes only its own files and restores the original enabled schedule policy. If code rollback is required, preserve the receipts, restore the prechange worker and coordinate separate removal of only these owned artifacts under the same readiness checks. No destructive or untested cold-boot rollback is claimed.

[Original operation and dependency requirements](README.md) · [Worker source](resume_automation.py) · [Persistent hold implementation](persistent_timer_holds.py) · [Tests](test_persistent_timer_holds.py) · [Native hold evidence](persistent-holds-verification.json) · [Current service evidence](current-service-checks.json)
