# Phoenix: system context and verified alert indexing

Deployed 2026-10-17 local time. This extends the visible-navigation change with a system-focused workflow: inventory or a machine inspector can open its Security coverage; a context strip preserves the selected system and provides Inventory, Security coverage and Clear links. Breadcrumbs identify the current workspace. Machine, coverage, storage, certificate and media tabs use URL routes rather than transient state only. Browser navigation and reload therefore preserve the selected route. The coverage table is searchable; empty search results differ from unavailable data. Configuration findings are summarized with detailed evidence expandable.

## Monitoring evidence

The Wazuh observer now retrieves bounded, read-only alert aggregates from the local indexer. It uses existing host-local certificates, which never leave the manager. TLS verifies the private CA; hostname checking is disabled only for the fixed loopback endpoint. No new credentials, remote query endpoint or index write permission was created. The existing local certificate is privileged; the helper's fixed query and root-only deployment do not constitute a new least-privilege indexer role.

The query returns agent IDs, 24-hour alert counts and latest timestamps, with size zero for document hits. It rejects timeouts and failed shards, caches for five minutes and exports no raw events. The UI displays unavailable/stale evidence distinctly. All twelve registered agent identities had recent searchable alerts in live verification. This verifies indexed alerts for those identities, not all raw-log delivery or all detection rules. Appliances forwarded through LOG share its agent identity; per-appliance index attribution and controlled test-event verification remain pending.

## Coverage notifications

Coverage evaluation now includes missing or stale index evidence. CTRL sends bounded health results over its existing SSH management path to a fixed helper on MON. The helper posts to local Alertmanager using the existing receiver. Issues must persist five minutes, stable labels support deduplication, active alerts refresh with a ten-minute expiry and recovery resolves them. State is root-only, identity fields are validated and input is bounded. Successful empty submissions verify API reachability without manufacturing an incident. Actual receiver delivery for a synthetic alert was not exercised. Email remains paused; no new receiver was introduced.

## Validation

Fifteen regression tests cover evidence freshness, offline exemptions, current versus historical drops, inventory timestamp semantics, index failures, notification delay, deduplication, recovery and invalid identities. Authenticated browser checks cover focused routes, inventory/coverage round trips, search, empty state, indexed-alert columns, evidence remaining expanded across refresh and mobile JavaScript errors. See receipts for exact tested outcomes.

`focused-coverage.png` shows the genuine deployed coverage page focused on the Git host. It is a point-in-time UI example, not proof of compliance. The screenshot is visually reviewed before publication and contains no WAN/VPN addresses, credentials, raw events or account details.

## Deployment and rollback

Controller files: existing `web/command.js`, `web/command.css`, `web/index.html`, and `execution/cerberus_status_monitor.py`; updated evaluator `execution/coverage_health.py`. Manager helper: `/usr/local/libexec/daemon_index_coverage.py`, invoked by the existing `/usr/local/bin/daemon-wazuh-observe`. MON helper: `/usr/local/libexec/daemon-coverage-alerts`; state: `/var/lib/daemon/coverage-alerts/state.json`.

The zero-context integration patch is tied to the preceding deployed revision; check with `git apply --check --unidiff-zero` before use. Source hashes were checked on initial deployment and rollback copies retained under `/var/backups/daemon/context-flow-*` on CTRL and `/var/backups/daemon/index-coverage-*` on the manager. Restore those originals to roll back. Stop invoking the MON helper when rolling back; existing submitted alerts expire within ten minutes. No service restarts, guest power changes, firewall policy changes or Plex changes were required.

## Remaining work

Per-appliance indexed-event attribution and controlled benign event receipts; proof of the complete notification receiver path; supported appliance health/drift checks; targeted failed-SCA remediation; richer contextual navigation for investigations and operational jobs. The previous scanner dependency review and publication are separate unfinished work, not claimed complete here.
