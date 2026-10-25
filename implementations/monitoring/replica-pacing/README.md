# Backup replication pacing and capture-loss investigation

## Deployed outcome — 25 October 2026

Forge's Caladan replica worker now caps archive copy, whole-file destination checksum reads, and the compressed input to native archive validation at 20 MiB/s. This preserves SHA-256 comparisons, VMA verification, encrypted SMB, source locks, free-space reserve, partial-file handling and backup retention. No detection rules or capture coverage were removed.

The prior running job was allowed to finish with its original 50 MiB/s copy policy. It successfully verified seven critical VM copies totalling 45,290,388,705 archive bytes; its representative VMA check passed and local originals remain. The new policy applies on the next invocation, not retroactively to a running Python process.

## Why this changed

The old worker limited writes but read destination archives without a bound. A measured verification phase read at 112 MiB/s. Passive header aggregates showed SMB traffic between the hypervisor and storage dominating that sample. A single Suricata worker was saturated. This is evidence of contention, not proof that all packet loss came from replication.

A 25-second diagnostic pause resumed automatically and had an independent safety-resume timer. It overlapped the sensor's 30-second statistics interval, so it did not provide an isolated causal measurement. After the replica completed, subsequent 30- and 60-second intervals still reported approximately 13% and 21% capture loss. Other traffic remained active. **Sensor remediation is not complete.** Do not suppress the existing capture-loss alerts or label inspection healthy.

## Implementation and installation

- [Reader and streaming helper](daemon_replica_io.py): independently paced blocks, full-file hashing and stdin feed for the existing zstd/VMA pipeline. Slow reads do not accumulate burst credit.
- [Guarded installer](install.py): exact deployed-worker SHA-256 guard, root-only checkpoint, compilation checks, byte-preservation and native zstd round-trip validation, atomic worker replacement. It does not restart or launch replication.
- [Tests](test_replica_io.py): exact bytes and effective rate, slow-read burst behavior, invalid rate rejection, changed-content checksum detection.
- [Verification](verification.json): dated deployed evidence and explicit pending acceptance.

This installer updates an existing replication deployment; it is not a standalone backup bootstrap. It requires the established `/usr/local/sbin/daemon-caladan-replica` revision identified by its guard, Python 3, zstd and VMA. Keep the installer and helper in one reviewed directory on Forge, then run:

```sh
python3 -B -m unittest discover -s . -p test_replica_io.py
sudo python3 install.py
```

Stop if the source revision differs or the helper already exists. Review the deployed changes instead of removing those guards. The installer prints a checkpoint path and the new worker checksum. No credentials are accepted or embedded.

## Acceptance and operations

Check the existing service and timer without triggering another copy:

```sh
systemctl status daemon-caladan-replica.service daemon-caladan-replica.timer
systemctl show daemon-caladan-replica.service -p Result -p TimeoutStartUSec
```

The local receipt `/var/lib/daemon/caladan-replica/current.json` must show a successful next run, both rate fields at 20 MiB/s, all seven expected VM IDs, and successful representative native validation. Inspect this receipt locally; do not publish raw receipts without sanitization. The service's two-hour deadline is unchanged. Roughly 45 GB copied and read back at the cap requires at least 72 minutes before storage/CPU overhead; validate the real duration rather than promising the deadline. The representative first archive adds its own read/verification time.

Four unit tests and deployed plain/compressed byte round trips passed. **Full next-run backup acceptance and capture-loss improvement under the new cap remain pending.** Existing sensor alerts remain enabled. A healthy backup result does not prove healthy packet inspection.

## Rollback

Wait for the active job to finish. Using the checkpoint printed by the installer, restore its `daemon-caladan-replica` file over `/usr/local/sbin/daemon-caladan-replica`, preserving ownership and mode. Remove `/usr/local/sbin/daemon_replica_io.py` only after confirming no running worker depends on it. No daemon reload is needed for a Python worker-source change. Restoring the previous source reinstates unbounded destination readback; do not treat rollback as a sensor fix.
