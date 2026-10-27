# Monitoring the monitor, and resolving genuine failures

System context: [mon](../../../docs/infrastructure/mon.md) · [phoenix](../../../docs/infrastructure/phoenix.md) · [argus](../../../docs/infrastructure/argus.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

October 25, 2026 follow-up to [evidence recovery](../evidence-recovery/README.md).

## Independent supervision

MON's existing Prometheus now evaluates controller endpoint availability, missing/stale supervisor evidence, and unresolved bounded-recovery failures. This works without an open Phoenix browser and continues when the controller VM or exporter fails. MON and the controller still share wider infrastructure dependencies; this is not independence from loss of their hypervisor, storage, power or network.

The existing controller exporter gained numeric metrics from the supervisor receipt. It exports no credentials, addresses, media titles or raw logs. A partial/malformed receipt fails validation. Expected-offline sources have their own metric and do not claim healthy scan coverage. The expected source registry is explicit: update the helper and supervisor together when adding or removing sources.

Three alerts are evaluated on MON:

| Alert | Condition and delay |
|---|---|
| PhoenixMonitoringEndpointUnavailable | Failed/missing `daemon_ctrl` scrape for two minutes |
| PhoenixMonitoringSupervisorStale | Receipt missing/invalid, older than three minutes or timestamp in the future, sustained for two minutes |
| PhoenixMonitoringRecoveryNeedsAttention | Unresolved evidence problem for five minutes |

These use the existing Alertmanager pipeline. No new email delivery, recipient or external notification service is claimed. The source itself can be unavailable while MON retains the incident. Recovery remains allowlisted and rate limited; an alert does not authorize a host reboot.

The supervisor's own timer now schedules sixty seconds after completion, so it avoids the elapsed-timer failure fixed earlier for Plex usage. Its existing timeout, pause mechanism and recovery budget remain intact.

## Rebuild and acceptance

On the reviewed controller baseline:

```sh
sudo python3 install_controller.py
sudo install -d /etc/systemd/system/daemon-coverage-freshness.timer.d
sudo install -m 644 70-completion-schedule.conf /etc/systemd/system/daemon-coverage-freshness.timer.d/70-completion-schedule.conf
sudo systemctl daemon-reload
sudo systemctl restart daemon-coverage-freshness.timer
python3 -B -m unittest discover -s . -p test_metrics.py
```

On MON, with the existing `/opt/promtool` and Prometheus service:

```sh
sudo python3 install_mon.py
/opt/promtool test rules alert-tests.yml
/opt/promtool test rules fault-tests.yml
```

The controller installer fingerprints the exporter, checkpoints it locally, adds [the metric helper](monitoring_metrics.py), and restarts only that exporter. Failure restores the old source. The MON installer validates rules and configuration, installs [the rules](daemon-monitoring-supervision.yml), and sends SIGHUP instead of restarting Prometheus. Check `/api/v1/rules` for loaded healthy rules and `/api/v1/query` for the live `daemon_monitoring_supervisor_*` metrics after a normal scrape.

Six Python tests cover healthy, missing, partial, failed, expected-offline and invalid-timestamp receipts. Promtool tests cover the healthy baseline plus endpoint loss, stale heartbeat and persistent attention. These are synthetic outage tests, not actual controller shutdowns.

Rollback: remove only the added rule file and reload Prometheus after validation; restore the checkpointed exporter and restart only its service; remove only the added timer drop-in and reload systemd. Do not remove existing alert groups or disable certificate checks.

## Critical backup replica capacity

The existing Forge critical-replica worker stopped because its 20 GiB free-space reserve would be breached. Its previous two verified sets remained intact. The dedicated 160 GiB thin ext4 filesystem was expanded online to 256 GiB. Before expansion the underlying approximately 5.8 TB thin pool was 60.94% allocated with metadata at 7.04%; the worker retained its original source freshness, copy checksum, native VMA validation and two-set retention checks.

[Exact guarded expansion](expand_recovery.py) requires the expected mount/type/size, idle worker, less than 70% thin-pool allocation, less than 50% metadata allocation, and over 512 GiB physical pool headroom. It checkpoints LVM metadata, extends only the dedicated LV, grows ext4, and checks the resulting size. It does not delete backups or modify guest disks. It is an exact-baseline operation, not an unlimited automatic expansion policy.

```sh
sudo python3 expand_recovery.py
sudo systemctl start --no-block daemon-critical-backup-replica.service
systemctl show daemon-critical-backup-replica.service -p ActiveState -p SubState -p Result
```

Do not shrink a live ext4 filesystem as a rollback. An allocation reversal requires a separately planned offline/rebuild procedure. LVM metadata alone is not a filesystem backup. Verify a new completed manifest and success metric before considering the failed replica resolved.

## Capture-loss investigation and tuning

The original five-minute observation reported about 4,544 drops/second and 29,038 packets/second (approximately 15.6%). Interface receive-error/drop counters were zero, with available CPU and memory headroom. Suricata reported loss at its capture stage, with no flow-memory exhaustion or alert-queue overflow in the inspected counters.

A rejected managed tuning trial changed only AF_PACKET ring size from 32,768 to 131,072 and maximum pending packets from 16,384 to 32,768. Seven workers, detection rules and traffic scope stay unchanged. It checkpoints the local Salt pillar and rendered YAML, applies only the native `suriconfig` state, validates using the installed Suricata binary, then restarts only Suricata. Rollback restores both checkpointed files and restarts that sensor. The brief inspection gap is not represented as continuous coverage.

The trial did not improve loss: a subsequent 120-second interval recorded 465,765 drops among 2,575,313 packets (18.09%). The original managed settings were restored. This failed experiment is documented as evidence, not a deployed optimization. The trial installer is deliberately excluded from the rebuild inputs.

This is not proof of maximum-throughput performance. Compare fresh packet/drop counter deltas after the counter reset; never compare a pre-restart total directly with a post-restart total. Preserve the existing loss alerts. Native validation loaded 52,492 rules with zero failed/skipped rules; the engine-start marker and new statistics are required beyond container-running status.

Primary references: [Security Onion Suricata tuning](https://docs.securityonion.net/en/2.4/suricata.html), [Suricata buffer tuning considerations](https://docs.suricata.io/en/suricata-7.0.17/performance/tuning-considerations.html). Installed-version native validation and observed behavior determine acceptance here.

## Other checks

Sonarr's transient health notices cleared on the next observation without a restart. Cleanup's controller-side timer is active and waiting; a busy queue defers cleanup safely and the thirty-minute schedule retries it. No deletion was forced to clear a warning.

The guarded replica rerun completed: 45,290,388,705 archive bytes across seven VMs, source/destination SHA-256 and native VMA verification through zstd passed, two retained sets, no partial set, and 161,439,719,424 bytes free at acceptance. MON observed the success metric and all three replica alerts inactive.

A bounded 10,000-header traffic sample found the largest observed path was Forge-01 to Caladan SMB (6,442 packets), with 1,151 reverse-direction packets. That sample suggests bulk replication is contributing to the saturated flow workload; it is not a complete traffic attribution or proof that all drops belong to that path. The Caladan replication service was active. Inspection remains enabled; its loss alerts remain firing. Further work must investigate per-flow processing and backup scheduling/rate controls without bypassing inspection or interrupting unrelated traffic.

See [dated receipts](verification.json) for actual outcomes and verification limits.
