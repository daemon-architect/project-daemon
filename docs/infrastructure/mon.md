# MON — metrics, dashboards and local alerts

[Home](../../README.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

MON runs Prometheus, Grafana and Alertmanager. It supervises Phoenix without requiring an open browser. It still shares hypervisor, network and power dependencies with the lab. [Phoenix](phoenix.md), [security services](security.md), [operating schedules](operations.md).

## Platform and dependencies

The dated guest inventory records DAEMON-MON-1 (also called MON) on Forge-01 with Debian 13, 2 vCPU and 4 GiB memory. [Resource/OS table](../../implementations/proxmox/rebuild-inventory/GUESTS.md). The service depends on usable disks, time, scrape paths, TLS trust and rule/configuration validation. A Grafana page responding is different from Prometheus receiving current samples or Alertmanager routing an incident.

## How independent supervision works

The controller exporter publishes bounded numeric supervisor evidence; it excludes raw logs, titles, addresses and credentials. MON evaluates three separate conditions: failed/missing controller scrape for two minutes; missing/invalid/expired/future supervisor receipt sustained for two minutes; unresolved recovery attention for five minutes. Expected-offline sources have their own state and do not claim scan coverage.

[Metric helper, rule files, installers and tests](../../implementations/monitoring/independent-supervision/README.md) document the exact change. The MON installer validates rules/configuration and reloads Prometheus with SIGHUP. The controller installer fingerprints/checkpoints the exporter and restarts only that exporter. Rollback removes only the added rules and restores the checkpointed exporter. Synthetic promtool outage tests do not mean the physical controller was shut down.

## Notifications

Stable labels deduplicate persistent conditions through the existing local Alertmanager path, and recovery resolves the incident. Dashboard/local alerts are implemented. Email delivery was deferred; the record must not imply a message reached an absent operator. Alerting cannot survive loss of every shared dependency merely because it lives on a different VM.

## Routine read-only checks

```sh
systemctl is-active prometheus grafana-server alertmanager
```

Use the configured authenticated endpoints to inspect loaded `/api/v1/rules`, current `/api/v1/query` results and expected targets. The published rule test commands run against synthetic fixtures and the reviewed `/opt/promtool`, as described in [the supervision runbook](../../implementations/monitoring/independent-supervision/README.md#rebuild-and-acceptance). Do not publish raw target inventories or notification credentials.

## Recovery evidence

The recorded isolated MON restore removed all virtual NICs before boot, disabled onboot, bounded resources/input and verified the local root filesystem, Grafana, Prometheus and Alertmanager. Ownership-checked cleanup followed. The recurring scheduler checks daily eligibility and makes a restore due after thirty days without a success, with resource/task/cleanup gates. [Forge recovery explanation](forge.md#backup-versus-tested-recovery), [dated receipt](../../evidence/recovery-and-media-20261015.json).

That is selected local service recovery, not live production integration or whole-site recovery. The scheduler source remains a publication gap stated in the Forge guide. Keep source configuration, rule/dashboard definitions, recovery and current scrape acceptance separate in [rebuild work](../REBUILD-CONTRACT.md).

## Current consumer source and configuration protection

[Prometheus consumer reconstruction and native evidence](../../implementations/monitoring/mon-consumer/README.md) covers the actual 13 scrape jobs/23 alert rules, site-binding schema, safe renderer, ownership guard and dedicated dynamic alert identity. Configuration directories are root-owned while data remains service-owned. Prometheus was not restarted; only the local adapter restarted and passed its HTTP/journal test. The exact adapter template requires its protected local literal profile. Full binary/base/access-policy/notification bootstrap and isolated complete-MON restoration remain distinct missing acceptance.
