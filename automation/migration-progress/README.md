# Migration progress: implementation and operations

This is a deployable monitoring component, not a full Phoenix bootstrap. It fixes cumulative reporting during intermediate-snapshot replication. It does not modify ZFS, replication settings or storage. The original sender remains running.

## Verified platforms and dependencies

[Collected platform inventory](platform-inventory.json): controller Debian 13, Python 3.13.5; source and destination TrueNAS 25.10.7, Python 3.11.9, x86-64. Source ZFS module 2.3.9-1 was observed. Do not install Debian updates independently on TrueNAS appliances.

Prerequisites: existing `/usr/local/sbin/daemon-caladan-network` collector with its `previous` migration state and `m=d.get('migration',{})` integration point; existing protected state directory; Python standard library; pinned, noninteractive SSH from the controller to the source with permission to read the sender's `/proc` accounting. This implementation uses the established management access; a new deployment should provision a restricted observer separately. Missing those prerequisites is a STOP condition, not permission to invent credentials or weaken SSH checks.

## Why the old report was wrong

The native sender title reports the current intermediate snapshot. The job reports the overall chain estimate. Combining them makes progress appear to go backward whenever a snapshot completes. The destination had 21 completed BACKUP snapshots while the current sender was on the next one. Its process write accounting already exceeded 4.6 TB.

A matching dry-run estimate covered 28 intermediate streams and 10,310,006,211,464 bytes. The native `9.38T` display uses binary units; the previous parser interpreted it as decimal. [OpenZFS 2.3.9 progress implementation](https://github.com/openzfs/zfs/blob/zfs-2.3.9/lib/libzfs/libzfs_sendrecv.c) and the installed TrueNAS parser were inspected. Snapshot/property checks and final content/restore verification remain separate from bytes written.

## Build and configure

From this directory on the controller:

```sh
python3 -m unittest discover -s . -p 'test_cumulative_progress.py'
python3 -m py_compile cumulative_progress.py install_progress_component.py
```

Expected: five tests pass. The module requires no pip packages.

Obtain the stable sender identity without printing its command line or secrets. Run on the source from a reviewed copy of the module:

```sh
sudo python3 - <<'PY'
from cumulative_progress import sender_sample
import json
print(json.dumps(sender_sample('SOURCE_POOL/DATASET@TARGET_SNAPSHOT')))
PY
```

Exactly one matching dataset sender is required. Identity binds boot ID, PID and start time. Keep the resulting identity in local configuration; do not publish raw operational state.

Calculate the stream estimate on the source using the same flags and snapshot range as the running job. For this deployment the relevant flags were large blocks, compressed stream, properties and intermediate snapshots:

```sh
sudo zfs send -nP -L -c -p -I SOURCE_POOL/DATASET@BASE_SNAPSHOT SOURCE_POOL/DATASET@TARGET_SNAPSHOT
```

`-n` makes this an estimate only. Never drop it during a progress diagnostic. Record the final `size` byte count; do not sum unrelated datasets or use pool disk usage as stream progress.

Create `/root/migration-progress-config.json`, mode 0600, from [the template](progress-config.example.json). Replace every placeholder locally. Match task ID, target, estimate and sender identity to the same running transfer. Then:

```sh
sudo python3 install_progress_component.py --config /root/migration-progress-config.json
sudo python3 /usr/local/sbin/daemon-caladan-network
```

The installer rejects unexpected collector structure and already-installed integrations. It retains a timestamped collector checkpoint and prints its path. The existing collector timer continues running; no new timer or replication restart is required.

## Acceptance and stop conditions

Inspect the protected state locally:

```sh
sudo python3 - <<'PY'
import json
from pathlib import Path
m=json.loads(Path('/opt/daemon/state/phoenix/caladan-network-current.json').read_text())['migration']
v=m.get('cumulative_progress',{})
print({k:v.get(k) for k in ['available','percent','written_bytes','estimated_stream_bytes','rate_bytes_per_second','eta_seconds','reason']})
PY
```

Require available/current observations, increasing cumulative bytes, unchanged identity and a rate after at least two observations ten seconds apart. The ETA is an estimate of the current chain only; it excludes later verification and production cutover. Rate uses up to ten minutes of retained samples. Counter reset, sender restart, missing process, stale data or implausible size makes overall progress unavailable instead of producing a false ETA. Native per-snapshot progress is retained separately. The estimate is capped below 100% while running; only native job completion and acceptance can establish success.

The deployed reporting fix passed five tests and live increasing-counter verification. Cumulative write accounting includes small diagnostic overhead and is approximate, not durable-content validation. Destination snapshot GUID/property checks and health guards continue independently.

## Rollback

Use the exact checkpoint path printed by the installer:

```sh
sudo cp -- /var/backups/daemon/EXACT_CHECKPOINT/daemon-caladan-network /usr/local/sbin/daemon-caladan-network
sudo python3 /usr/local/sbin/daemon-caladan-network
```

This restores the previous observer only. It must not stop the ZFS sender, abort replication, change datasets or restore old application data. Retain the diagnostic evidence and label the old native counter as per-snapshot rather than overall progress.
