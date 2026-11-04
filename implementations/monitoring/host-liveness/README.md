# Registered host liveness

This is the actual compatibility producer for the existing eight-host reachability cohort. Six remote systems answer Ansible's Python ping over strictly verified, non-reused SSH; the controller verifies its local Python runtime/hostname; Cerberus is checked through its existing fresh restricted-native observer and four exact core Monit results. It does not claim application health, security cleanliness or coverage of every Enterprise asset. Those remain separate twelve-host automation and 39 functional checks.

[Worker](host_liveness.py) · [Installer](install.py) · [Profile schema](settings.example.json) · [Entrypoint](daemon-health-check.sh) · [Read-only service](units/daemon-host-liveness.service) · [Registry migration](upgrade_monitoring.py) · [Strict-default migration](enforce_ansible_trust.py) · [Pins](SOURCE-MANIFEST.json) · [Dated evidence](verification.json)

## Why this change exists

The old aggregate called Ansible against every inventory member with a generic root identity. Cerberus correctly rejected that identity even while its restricted appliance observer worked. The controller's own default root key is likewise not authorized for self-login. Granting either broader login would hide a transport mismatch by expanding authority. The new producer uses each existing supported path and retains the exact inventory contract. A missing, duplicate or unexpected host fails; dropping a failing host is not a repair.

The original global Ansible setting also disabled host-key checking. Six remote probes now explicitly use the existing private identity, verified known-host pins, `-c ssh`, a new non-multiplexed connection and strict checking. Global default checking was independently enabled. The controller's alias pin was derived only from its own native public host key matching an already trusted address pin, then verified in an actual new connection. No keyscan/accept-new, authorized-key change, private-key copying, new login grant or credential update occurred. Its ungranted self-login remains ungranted; identity verification and authentication authorization are separate results.

## Requirements and dependency order

Observed platform: Debian 13 amd64, Python 3.13.5, ansible-core 2.19.11, OpenSSH, systemd. The worker itself uses only the Python standard library. Supply Ansible through the environment's approved package process; this directory does not recreate its full package mirror.

1. Provision the controller OS/Python/systemd and the base Phoenix state/read permissions.
2. Provision approved SSH authorization and independently verified host pins through the protected credential process. Keys and site addresses are never in this repository.
3. Reconcile the exact Ansible inventory and local hostname. Root owns the config/inventory; neither may be group/other writable. The observed files were tightened from 0664 to 0644 without changing their content.
4. Establish the existing restricted Cerberus observer and its original minute schedule. [Current collector source](../../phoenix-clean-install/payload/opt/daemon/phoenix/execution/cerberus_status_monitor.py) is an integration prerequisite. Its [recovered fixed-command receiver source/renderer/native acceptance](../cerberus-observer/README.md), native Monit configuration and separate protected identity/authorization must already be accepted. This component does not bootstrap a new firewall or its full receiver authority.
5. Install this producer and, if needed, the [fresh guardian](../../phoenix-clean-install/providers/freshness/README.md) and [metrics/MON integration](../../phoenix-clean-install/providers/metrics/README.md). Keep the full checkout for their shared pinned registry.
6. Accept the real data path, then register bounded supervision. Neither an installer nor a current JSON file proves whole-environment rebuilding or sustained unattended acceptance.

## Prepare protected local inputs

Run from the reviewed checkout:

```sh
set -e
python3 -B -m unittest discover -s implementations/monitoring/host-liveness -p 'test_*.py'
cd implementations/monitoring/host-liveness
umask 077
sudo install -d -m 0700 /root/phoenix-provision
sudo install -m 0600 settings.example.json /root/phoenix-provision/host-liveness.json
```

Edit that root-private JSON locally: absolute config/inventory/key/known-host/state paths, exact eight inventory aliases, the local controller's hostname and the already operational native source. The example identity is a pathname placeholder, not a bundled key. `ansible.cfg.example` and `hosts.example.yml` preserve the configuration shape; replace their reserved documentation addresses locally. Do not overwrite a working inventory with these examples. All profiles have exact schemas and unsafe metadata/symlinks stop execution. The native input must be available, match Cerberus's expected identity, be no older than 180 seconds and have exactly one OK result for each required core check. Deliberately stopped remote subjects in Monit are not counted as appliance-core failures.

## Fresh placement and deliberate activation

```sh
sudo python3 install.py --profile /root/phoenix-provision/host-liveness.json
sudo systemd-analyze verify /etc/systemd/system/daemon-host-liveness.service
sudo systemctl daemon-reload
sudo systemctl start daemon-host-liveness.service
systemctl show daemon-host-liveness.service -p Result -p ExecMainStatus -p NoNewPrivileges -p ProtectSystem -p CapabilityBoundingSet
sudo python3 - <<'PYCODE'
import json
from pathlib import Path
r=json.loads(Path('/opt/daemon/state/health/health-current.json').read_text())
assert r['expected_host_count']==8 and r['healthy_count']==8 and r['unhealthy_count']==0
assert r['overall']=='healthy'
print({'healthy':r['healthy_count'],'unhealthy':r['unhealthy_count']})
PYCODE
```

The installer starts/enables nothing and refuses an unknown existing runtime/profile. It checkpoints originals, installs config/worker/service before switching the entrypoint and uses atomic file replacement with file/directory fsync. Existing entrypoint replacement additionally needs its independently reviewed `--expected-current-sha256`; an older worker needs `--expected-worker-sha256`. Do not substitute the new digest for an unknown installed source. On the actual deployment the old entrypoint digest was `b2dc83991348371dc19d42d11b5e33ac71d77ea7f3f52026b60c5d10cb8be6a7`.

## Scheduling and supervision

There is intentionally no second periodic liveness timer. The existing `daemon-control-cycle.timer` owns the regular cycle (boot +2 minutes, then five-minute monotonic cadence, 30-second accuracy). [Original owner units](units/) are reference dependencies; installing the new producer does not overwrite or enable that broad operational pipeline. The old callers keep the same script path and compatibility receipt fields. A degraded snapshot returns zero so downstream event/decision stages still run; inspect the actual receipt, not only the exit status.

The shared registry now has 22 contracts, 21 timed data targets and 19 producer owners. Host liveness has a 600-second expiry. A missed/malformed snapshot can queue only `daemon-host-liveness.service`, never the broad control-cycle action pipeline. The parent timer must already be enabled/active; a deliberately stopped/disabled schedule stays held. Existing global maintenance pause, shared three-attempt/day limit and 900-second cooldown remain. Fresh coherent host failures remain attention with safe per-host reasons; the guardian does not retry application logins, alter keys or pretend a refresh fixed the cause.

For the known prior 21-contract deployment, immediately after the successful read-only refresh above:

```sh
sudo python3 upgrade_monitoring.py --reload-metrics
```

The narrow exact-source migration preserves the profile, unexpired retry history and existing timer; only the metrics exporter reloads when the registry changes. An already current migration changes/restarts nothing. Fresh guardian/metrics installs already consume the current 22-contract source. Native guardian/profile/history/metrics prerequisites must exist; this migration is not a substitute for their fresh installation.

Verify ordinary cycles and independent MON, without starting the broad control pipeline as a test:

```sh
systemctl show daemon-control-cycle.timer -p ActiveState -p SubState -p LastTriggerUSec -p NextElapseUSecMonotonic
curl --fail --max-time 10 http://127.0.0.1:9124/metrics
```

An empty realtime deadline is normal for this monotonic timer. In MON's existing Prometheus query interface verify `daemon_control_health == 1`, healthy hosts 8, unhealthy hosts 0, supervisor available 1 and `daemon_monitoring_source_healthy{source="Host liveness"} == 1`. MON's existing 15-second scrape and alert rules remain. Phoenix Coverage shows the registered count, timestamp, expiry, schedule and underlying reason; Records/tasks distinguish the reachability cohort from application/security acceptance.

## Optional one-time strict-default repair

A fresh `ansible.cfg.example` is strict already. Use the following only for an independently reviewed existing config with exactly one false setting and an already trusted local address pin. Set the variables locally; they are not exported:

```sh
sudo python3 enforce_ansible_trust.py --config "$ANSIBLE_CONFIG_PATH" --known-hosts "$KNOWN_HOSTS_PATH" --self-alias "$CONTROLLER_ALIAS" --self-address "$CONTROLLER_LOCAL_ADDRESS" --identity "$EXISTING_IDENTITY_PATH" --expected-config-sha256 "$REVIEWED_CONFIG_SHA256"
```

Unknown aliases, mismatched local/public pins, concurrent changes and failed peer verification stop. Existing unrelated pins are preserved. An ordinary authentication rejection can still establish that strict peer verification succeeded; the helper does not grant the missing login. Failure-branch/concurrent-pin safeguards have unit tests; the actual dated positive migration used the same identity/pin policy before the final helper-only failure-branch refinement. Do not disable strict checking again merely to rerun this migration.

## Failure, security and rollback

The root-private profile/lock, protected regular-file inputs, exact cohort, finite native freshness, 1 MiB child-output bound, 60-second remote deadline and process-group cleanup limit damage from malformed/slow dependencies. Only safe reason codes enter receipts; raw Ansible messages are not retained or exported. Timestamp-only green is refused. Atomic current/history/secondary Phoenix copies preserve existing permissions. Root identity and management access remain important authority; the empty-capability/read-only service sandbox does not eliminate root's credential-reading authority.

Stop for unknown source/config changes, stale native data, unsafe ownership, unavailable SSH dependencies or an unexpected cohort. Do not lift a deliberate power/schedule hold, erase security findings or reset the original observation window. Investigate the reason; fresh execution is not proof of recovery.

To roll back a failed producer replacement, wait for the read-only oneshot to finish and use the exact returned private checkpoint. Verify its `metadata.json`, old digest and file ownership before restoring its entrypoint with `sudo install -o root -g root -m 0755 "$CHECKPOINT/entrypoint" /opt/daemon/scripts/daemon-health-check.sh`. Restore a worker only if that checkpoint recorded an original; remove newly placed runtime/profile/service only when its metadata says absent and its bytes still match this release. Preserve all health history, observer times, keys and unrelated settings. Do not restore a weak global host-key default as a convenience fix.

For the registry migration, its checkpoint has `guardian`, `registry`, original profile and budget evidence. Restore both prior pinned source files together with their original recorded modes/owners, then restart only `daemon-control-exporter.service` if the registry actually changed. Never replace live budget history with the checkpoint: retain attempts made after deployment. Do not remove shared modules used by other current components. Recheck native counts, real schedules, Phoenix and independent MON after any rollback. No application, VM, firewall or credential rollback is included.

## Acceptance and remaining scope

[Dated aggregate proof](verification.json) records actual sandboxed 8/8 health, new-source registration, normal scheduler progress, independent MON samples, 39 functional checks and retained original findings/window. Thirty-six producer/installer/trust tests, 41 guardian tests and 36 metrics tests pass. Source pins bind the exact deployed runtime; final installer/trust rollback improvements are source-tested without repeating an already accepted production migration. New policy regressions use isolated mocks, not deliberate production failure injection. A fresh whole-OS producer/receiver/MON rebuild, full environment restore, remaining original integrity reviews, sustained capture and the unchanged seven-day/final audit remain unfinished.
