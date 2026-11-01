# Native recovery progress

The nightly Arrakis copy advanced from 233 GB (79%) to 284 GB (97%) while Phoenix called it stalled. The controller was applying the old one-time migration estimator to production recovery. When the old sender baseline could no longer be found, that estimator deliberately stripped its untrusted counters. This also removed the valid native recovery counters used by the stall detector.

The NAS adapter now identifies production recovery from all eight configured encrypted source paths. The controller bypasses the historical sender estimator for that phase and preserves the native task/snapshot byte counters. Actual counter or task-state changes advance `last_progress_at`; unchanged values do not. The original historical migration branch remains available, including its fail-closed counter handling. No job, data, retention, credential or schedule changed, and no transfer was restarted.

[Parent verifier and operation guide](../README.md) · [NAS adapter](../migration_status.py) · [Actual controller collector](daemon-caladan-network) · [Historical estimator dependency](cumulative_progress.py) · [Four execution-path regression tests](test_progress_path.py) · [Dated live evidence](verification-20261101.json)

## Prerequisites and installed paths

Observed platform: CTRL is Debian 13 / Python 3.13; both NAS systems report TrueNAS 25.10.7. The collector uses only the standard Python library and the existing SSH client. Its optional historical branch imports `cumulative_progress.py`. The NAS adapter uses the installed native TrueNAS client. This repair requires the existing link observer and middleware configuration; it is not an entire NAS/collector bootstrap.

| Component | Actual path and dependency |
|---|---|
| NAS adapter | `/home/truenas_admin/migration_status.py`, imported by the established forced SSH observer |
| Controller collector | `/usr/local/sbin/daemon-caladan-network` |
| Historical helper | `/usr/local/sbin/cumulative_progress.py`; no sender probe is made for production recovery |
| Protected SSH identity | `/opt/daemon/secrets/caladan-network-observer`; root-only private key supplied separately |
| Pinned host keys | `/opt/daemon/secrets/caladan-network-known-hosts`; verify through the established trusted management path |
| Controller output | `/opt/daemon/state/phoenix/caladan-network-current.json`; existing web-readable ownership/access retained |
| Native invocation | `daemon-caladan-network.service` and its existing one-minute timer |
| Consumers | Phoenix model and recovery incident classifier; Caladan source inspector and link view |

The code retains this installation's LAN destinations. `HostKeyAlias` is a pinned identity label from the original enrollment; the connection still goes to the explicit current Caladan address. Preserve the established binding rather than replacing trust with an unverified host-key scan. The optional historical configuration has fields `target`, `source_host`, `identity`, `estimated_stream_bytes` and `task_id`; real runtime values remain local. Production recovery does not require that obsolete sender baseline.

## Test and deploy

From this directory:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py' -v
sha256sum daemon-caladan-network cumulative_progress.py ../migration_status.py
```

The tests execute the actual collector with a temporary state directory and fake SSH responses. They verify native counter retention, no legacy sender call for production, real-change freshness, no false advancement from unchanged bytes, and retained historical routing. They are isolated contract tests, not live throughput evidence.

The [standalone source installer](atomic_replace.py) permits only the two listed targets, refuses checksum drift or invalid Python, preserves ownership/mode and writes an exact root-only checkpoint. Its three isolated transaction tests pass. The live repair used the established guarded atomic transport wrapper; no clean-host deployment is claimed. Stage through the existing protected administration paths. On Caladan, from a root shell in the staged component directory:

```sh
python3 atomic_replace.py --target nas --source ../migration_status.py --expected-current-sha256 '<VERIFIED_INSTALLED_OBSERVER_SHA256>'
```

On CTRL, deploy the collector with `python3 atomic_replace.py --target controller --source ./daemon-caladan-network --expected-current-sha256 '<VERIFIED_INSTALLED_COLLECTOR_SHA256>'`. Review and save the installed checksum before each command; stop on drift. The unchanged historical helper is included to make its dependency explicit; do not overwrite a different installed helper without reviewing its drift. Start only the existing read-only collector if immediate evidence is needed:

```sh
systemctl start daemon-caladan-network.service
systemctl show daemon-caladan-network.timer -p ActiveState -p NextElapseUSecRealtime -p NextElapseUSecMonotonic -p LastTriggerUSec
```

Require a later natural collector timestamp, `recovery_phase=production_recovery`, native current-task scope and no applied historical estimator. During a future active batch, native counters should be preserved; unchanged counters must not refresh progress. The dated live batch had already finished before the post-patch observation, so it does not prove in-flight counter behavior; that is covered by the execution-path tests and must be observed on the next real batch. Do not restart a transfer simply to generate evidence.

## Acceptance and rollback

After the scheduled metadata deadline, separately require all eight native jobs finished, scheduled PASS, all thirteen current midnight snapshot GUIDs matched and no filesystem-property/encryption/read-only/resume-state issue. This remains metadata acceptance, not application restore readiness. In Phoenix, inspect **Source status → Caladan link observation**, Overview and the project record. Native schedules continue independently of the browser or assistant.

Rollback uses the exact Caladan `migration_status.before-native-progress-*` checkpoint and CTRL `/var/backups/daemon/native-recovery-progress-*` checkpoint made by deployment. Restore only their module/collector, preserve owner/mode, and rerun the existing read-only collector. This can reintroduce the false historical-estimator stall warning; rollback success is not evidence of healthy copying. No credential or replication rollback is involved.


To roll back a deployment made by this helper, use its exact printed checkpoint: `python3 atomic_replace.py --target controller --source '<PRINTED_CHECKPOINT>/before.py' --expected-current-sha256 '<VERIFIED_DEPLOYED_COLLECTOR_SHA256>'`. Use `--target nas` on Caladan with its own checkpoint and checksum. This restores source through the same drift and atomic-write guards; it does not restart a copy.
