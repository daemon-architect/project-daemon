# Version-matched Phoenix source

Current R69.18read-only base now has [fresh-OS/native/API/browser acceptance](acceptance/offline/verification-current-20261105.json), including28 actual desktop/mobile views, exact source identities and owned cleanup. [Reusable QA commands and authority boundaries](acceptance/offline/BROWSER-ACCEPTANCE.md) and a [dated Debian image lock](acceptance/offline/image-source/README.md) are supplied directly. This proves the current scoped base on a prepared host; whole-environment reconstruction and fresh-host/receiver/identity bootstrap remain separate.

CurrentR69.18includes [current work record selection](../phoenix-records-ordering/README.md), built from the same guarded transform applied to normalized and native assets. Both record views show the newest retained IDs; complete source, exact commands, native cases, actual desktop/mobile and rollback evidence are supplied. Existing producer/rebuild limits remain explicit.

CurrentR69.17includes [trust and reference recovery](../monitoring/trust-and-reference/README.md). The same guarded frontend transformation updates this normalized payload; complete current collector/native producer, public-pin template, exact dependency/deployment/rollback and dated existing-owner acceptance are supplied directly. Isolated full reconstruction remains an independent unfinished gate.

Current R69.16 includes [native anomaly evidence](../wazuh-anomaly/README.md) in existing frontend bundles. The component supplies indexer models/principals, minute observer, retention, fixed-health-response integration, version-guarded UI bundler, units, exact operations/rollback and actual live acceptance. Existing Wazuh/transport bootstrap and isolated fresh-environment acceptance remain separate.

Current R69.15 wireless scan/API/UI source is included in the payload. The [wireless component](../wireless-assessment/README.md) supplies the root observer, catalog/worker, site-setting schemas, units, exact deployment/rollback and native acceptance. Complete operational authority is still a separate acceptance gate.

Primary interface: R69.14. API/provider source revisions are identified by Git and exact provenance. Worker files are recovered deployed implementations; copying a worker does not configure its external providers or enable its schedule. Runtime state, identities, private configuration, databases and keys are supplied separately.

| Source | Purpose |
|---|---|
| [`opt/daemon/phoenix/api/alert_details.py`](payload/opt/daemon/phoenix/api/alert_details.py) | Read-only, secret-redacted network detection detail from existing evidence. |
| [`opt/daemon/phoenix/api/argus_read.py`](payload/opt/daemon/phoenix/api/argus_read.py) | Fixed read-only Fleet/ingest inventory and bounded retained-PCAP extraction. |
| [`opt/daemon/phoenix/api/broker_auth.py`](payload/opt/daemon/phoenix/api/broker_auth.py) | Private service-to-service authorization; never expose these tokens to clients. |
| [`opt/daemon/phoenix/api/delivery_check_action.py`](payload/opt/daemon/phoenix/api/delivery_check_action.py) | Fixed manual trigger for delivery verification. |
| [`opt/daemon/phoenix/api/encrypted_cleanup_action.py`](payload/opt/daemon/phoenix/api/encrypted_cleanup_action.py) | Fixed manual trigger for archive and Plex orphan cleanup. |
| [`opt/daemon/phoenix/api/environment_api.py`](payload/opt/daemon/phoenix/api/environment_api.py) | Serve the precomputed model; never collect remotely in a web request. |
| [`opt/daemon/phoenix/api/evidence_time.py`](payload/opt/daemon/phoenix/api/evidence_time.py) | Bounded producer-time evidence. A copied file cannot refresh its observation. |
| [`opt/daemon/phoenix/api/exercise_api.py`](payload/opt/daemon/phoenix/api/exercise_api.py) | Authenticated Range exercise catalog and bounded request inbox. |
| [`opt/daemon/phoenix/api/guest_console.py`](payload/opt/daemon/phoenix/api/guest_console.py) | Same-origin console HTTP and WebSocket forwarding; no host credentials reach browsers. |
| [`opt/daemon/phoenix/api/guest_terminal.py`](payload/opt/daemon/phoenix/api/guest_terminal.py) | Forge guest command sessions. Commands never execute in the host shell. |
| [`opt/daemon/phoenix/api/infrastructure_inventory.py`](payload/opt/daemon/phoenix/api/infrastructure_inventory.py) | Read-only Forge observer and file-backed API; the web service needs no SSH key. |
| [`opt/daemon/phoenix/api/lab_recovery.py`](payload/opt/daemon/phoenix/api/lab_recovery.py) | Read the collected lab recovery state and validate reset requests. |
| [`opt/daemon/phoenix/api/operation_audit.py`](payload/opt/daemon/phoenix/api/operation_audit.py) | Secret-free operation attribution from the authenticated server connection. |
| [`opt/daemon/phoenix/api/operations.py`](payload/opt/daemon/phoenix/api/operations.py) | Bounded operations queue; SSH authority stays in a separate worker. |
| [`opt/daemon/phoenix/api/proton_api.py`](payload/opt/daemon/phoenix/api/proton_api.py) | Authenticated staging and bounded activation queue; keys never enter responses. |
| [`opt/daemon/phoenix/api/proton_location.py`](payload/opt/daemon/phoenix/api/proton_location.py) | Match provider-profile location hints to a runtime peer; never guess by IP. |
| [`opt/daemon/phoenix/api/proton_profile.py`](payload/opt/daemon/phoenix/api/proton_profile.py) | Strict data-only WireGuard profile intake. No hooks, shell, DNS or routes applied. |
| [`opt/daemon/phoenix/api/reminders.py`](payload/opt/daemon/phoenix/api/reminders.py) | Persistent operator reminders, independent of infrastructure execution. |
| [`opt/daemon/phoenix/api/request_intake.py`](payload/opt/daemon/phoenix/api/request_intake.py) | Claim bounded requests into worker-owned records; never trust result/status fields. |
| [`opt/daemon/phoenix/api/secure_transport.py`](payload/opt/daemon/phoenix/api/secure_transport.py) | TLS transport and browser access boundary for Phoenix. |
| [`opt/daemon/phoenix/api/server.py`](payload/opt/daemon/phoenix/api/server.py) | Worker implementation; review its main entry point and dependencies |
| [`opt/daemon/phoenix/api/session_auth.py`](payload/opt/daemon/phoenix/api/session_auth.py) | Password authentication with revocable, expiring browser sessions. |
| [`opt/daemon/phoenix/api/shodan_lookup.py`](payload/opt/daemon/phoenix/api/shodan_lookup.py) | Authenticated, manually requested, passive public-IP enrichment only. |
| [`opt/daemon/phoenix/api/site_bindings.py`](payload/opt/daemon/phoenix/api/site_bindings.py) | Optional root-owned site adapters. Runtime values stay outside application source. |
| [`opt/daemon/phoenix/api/soc_api.py`](payload/opt/daemon/phoenix/api/soc_api.py) | Authenticated handlers; the HTTP process never executes SSH or capture commands. |
| [`opt/daemon/phoenix/api/staging_action.py`](payload/opt/daemon/phoenix/api/staging_action.py) | Authenticated fixed-target controls; no arbitrary commands or job deletion. |
| [`opt/daemon/phoenix/api/staging_broker.py`](payload/opt/daemon/phoenix/api/staging_broker.py) | Socket-activated, peer-checked bridge for two fixed staging operations. |
| [`opt/daemon/phoenix/api/staging_client.py`](payload/opt/daemon/phoenix/api/staging_client.py) | Unprivileged Phoenix client for the fixed staging-control socket. |
| [`opt/daemon/phoenix/api/tools_api.py`](payload/opt/daemon/phoenix/api/tools_api.py) | Uses Phoenix's existing authenticated GET and mutation guards. |
| [`opt/daemon/phoenix/api/traffic.py`](payload/opt/daemon/phoenix/api/traffic.py) | Bounded lab-only traffic status and fixed start/pause operations. |
| [`opt/daemon/phoenix/execution/argus_deep_monitor.py`](payload/opt/daemon/phoenix/execution/argus_deep_monitor.py) | Resolve existing ARGUS references into bounded, redacted structured evidence. |
| [`opt/daemon/phoenix/execution/argus_event_index.py`](payload/opt/daemon/phoenix/execution/argus_event_index.py) | Bounded derived index for Phoenix detection details; original logs stay unchanged. |
| [`opt/daemon/phoenix/execution/arrakis_monitor.py`](payload/opt/daemon/phoenix/execution/arrakis_monitor.py) | Observe the known Arrakis storage host without changing its configuration. |
| [`opt/daemon/phoenix/execution/bandwidth.py`](payload/opt/daemon/phoenix/execution/bandwidth.py) | Derive bounded WAN observations; never bridge counter resets or collection gaps. |
| [`opt/daemon/phoenix/execution/bandwidth_activity.py`](payload/opt/daemon/phoenix/execution/bandwidth_activity.py) | Bounded WAN event correlation. A matched workflow does not prove WAN attribution. |
| [`opt/daemon/phoenix/execution/broker_auth.py`](payload/opt/daemon/phoenix/execution/broker_auth.py) | Private service-to-service authorization; never expose these tokens to clients. |
| [`opt/daemon/phoenix/execution/cerberus_status_monitor.py`](payload/opt/daemon/phoenix/execution/cerberus_status_monitor.py) | Read-only Cerberus observations; no wake or control commands. |
| [`opt/daemon/phoenix/execution/console_gateway.py`](payload/opt/daemon/phoenix/execution/console_gateway.py) | Loopback-only, guest-scoped RFB sessions over the existing Forge SSH identity. |
| [`opt/daemon/phoenix/execution/controller_certificate.py`](payload/opt/daemon/phoenix/execution/controller_certificate.py) | Run the existing controller renewal service and verify public certificate metadata. |
| [`opt/daemon/phoenix/execution/coverage_health.py`](payload/opt/daemon/phoenix/execution/coverage_health.py) | Deterministic telemetry checks; no network calls, secrets or raw events. |
| [`opt/daemon/phoenix/execution/enterprise_journal_relay.py`](payload/opt/daemon/phoenix/execution/enterprise_journal_relay.py) | Observe native Enterprise TLS logging; do not duplicate or forward journal records. |
| [`opt/daemon/phoenix/execution/exit_identity.py`](payload/opt/daemon/phoenix/execution/exit_identity.py) | Only publish fresh, peer-matched, route-verified exit measurements locally. |
| [`opt/daemon/phoenix/execution/feed_coverage_monitor.py`](payload/opt/daemon/phoenix/execution/feed_coverage_monitor.py) | Collect bounded indexed-feed coverage with bounded, redacted source records and human-readable interpretation. |
| [`opt/daemon/phoenix/execution/lab_monitor.py`](payload/opt/daemon/phoenix/execution/lab_monitor.py) | Observe declared Forge guests; no switch/firewall access. |
| [`opt/daemon/phoenix/execution/lab_reconciler.py`](payload/opt/daemon/phoenix/execution/lab_reconciler.py) | Bounded, autonomous power and service recovery for explicitly declared lab VMs. |
| [`opt/daemon/phoenix/execution/lab_recovery_monitor.py`](payload/opt/daemon/phoenix/execution/lab_recovery_monitor.py) | Publish bounded Forge lab-baseline status for Phoenix. |
| [`opt/daemon/phoenix/execution/lab_security_monitor.py`](payload/opt/daemon/phoenix/execution/lab_security_monitor.py) | Read sanitized sandbox evidence without connecting the sandbox to management. |
| [`opt/daemon/phoenix/execution/network_telemetry.py`](payload/opt/daemon/phoenix/execution/network_telemetry.py) | Interpret bounded source records without inventing missing network evidence. |
| [`opt/daemon/phoenix/execution/observe-security-forge.py`](payload/opt/daemon/phoenix/execution/observe-security-forge.py) | Worker implementation; review its main entry point and dependencies |
| [`opt/daemon/phoenix/execution/proton_egress_supervisor.py`](payload/opt/daemon/phoenix/execution/proton_egress_supervisor.py) | Observe Cerberus Proton and publish a fail-closed media acquisition heartbeat. |
| [`opt/daemon/phoenix/execution/proton_exit_collector.py`](payload/opt/daemon/phoenix/execution/proton_exit_collector.py) | Approved HTTPS exit measurement, published only with live wg4 state proof. |
| [`opt/daemon/phoenix/execution/range_log_bridge.py`](payload/opt/daemon/phoenix/execution/range_log_bridge.py) | Bounded, redacted RANGE journal transport through Forge QGA; no network uplink. |
| [`opt/daemon/phoenix/execution/range_windows_event_bridge.py`](payload/opt/daemon/phoenix/execution/range_windows_event_bridge.py) | Bounded Windows Event Log collection through Forge QGA into isolated Range Wazuh. |
| [`opt/daemon/phoenix/execution/renew_web_certificate.py`](payload/opt/daemon/phoenix/execution/renew_web_certificate.py) | Renew Phoenix's server certificate atomically; never replace a valid certificate on failure. |
| [`opt/daemon/phoenix/execution/scanner_monitor.py`](payload/opt/daemon/phoenix/execution/scanner_monitor.py) | Read scanner runtime and completed image reviews through the guest agent. |
| [`opt/daemon/phoenix/execution/terminal_broker.py`](payload/opt/daemon/phoenix/execution/terminal_broker.py) | Loopback-only guest command transport; web service never receives SSH keys. |
| [`opt/daemon/phoenix/execution/traffic_monitor.py`](payload/opt/daemon/phoenix/execution/traffic_monitor.py) | Read real GHOSTS process evidence and execute two bounded lab-only controls. |
| [`opt/daemon/phoenix/execution/vulnerability_health.py`](payload/opt/daemon/phoenix/execution/vulnerability_health.py) | Bounded notification projection; findings are review signals, not compromise claims. |
| [`opt/daemon/phoenix/execution/windows_license.py`](payload/opt/daemon/phoenix/execution/windows_license.py) | Fixed supported Windows licensing inspection and manual rearm. |
| [`opt/daemon/phoenix/execution/worker.py`](payload/opt/daemon/phoenix/execution/worker.py) | Run a fixed action vocabulary. Never accept shell commands from the UI. |
| [`opt/daemon/phoenix/web/console.html`](payload/opt/daemon/phoenix/web/console.html) | Browser interface or stylesheet |
| [`opt/daemon/phoenix/web/terminal.html`](payload/opt/daemon/phoenix/web/terminal.html) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-exercises/exercise_api.py`](payload/opt/daemon/phoenix-exercises/exercise_api.py) | Authenticated Range exercise catalog and bounded request inbox. |
| [`opt/daemon/phoenix-exercises/retention.py`](payload/opt/daemon/phoenix-exercises/retention.py) | Bound only exercise-owned receipts; never traverse unrelated storage. |
| [`opt/daemon/phoenix-exercises/worker.py`](payload/opt/daemon/phoenix-exercises/worker.py) | Fixed-target Range exercise executor. Never accepts commands, paths or VMIDs. |
| [`opt/daemon/phoenix-next/web/api.js`](payload/opt/daemon/phoenix-next/web/api.js) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/assurance.css`](payload/opt/daemon/phoenix-next/web/assurance.css) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/assurance.js`](payload/opt/daemon/phoenix-next/web/assurance.js) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/command.css`](payload/opt/daemon/phoenix-next/web/command.css) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/command.js`](payload/opt/daemon/phoenix-next/web/command.js) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/diagnostics.js`](payload/opt/daemon/phoenix-next/web/diagnostics.js) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/environment.css`](payload/opt/daemon/phoenix-next/web/environment.css) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/environment.js`](payload/opt/daemon/phoenix-next/web/environment.js) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/index.html`](payload/opt/daemon/phoenix-next/web/index.html) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/intelligence.css`](payload/opt/daemon/phoenix-next/web/intelligence.css) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/intelligence.js`](payload/opt/daemon/phoenix-next/web/intelligence.js) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/investigation.js`](payload/opt/daemon/phoenix-next/web/investigation.js) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/navigation.css`](payload/opt/daemon/phoenix-next/web/navigation.css) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-next/web/plex.css`](payload/opt/daemon/phoenix-next/web/plex.css) | Browser interface or stylesheet |
| [`opt/daemon/phoenix-proton-profiles/activation_worker.py`](payload/opt/daemon/phoenix-proton-profiles/activation_worker.py) | Root-only activation broker: profile IDs in, sanitized action receipts out. |
| [`opt/daemon/phoenix-proton-profiles/proton_api.py`](payload/opt/daemon/phoenix-proton-profiles/proton_api.py) | Authenticated staging and bounded activation queue; keys never enter responses. |
| [`opt/daemon/phoenix-proton-profiles/proton_location.py`](payload/opt/daemon/phoenix-proton-profiles/proton_location.py) | Match provider-profile location hints to a runtime peer; never guess by IP. |
| [`opt/daemon/phoenix-proton-profiles/proton_profile.py`](payload/opt/daemon/phoenix-proton-profiles/proton_profile.py) | Strict data-only WireGuard profile intake. No hooks, shell, DNS or routes applied. |
| [`opt/daemon/phoenix-proton-profiles/worker.py`](payload/opt/daemon/phoenix-proton-profiles/worker.py) | Worker implementation; review its main entry point and dependencies |
| [`opt/daemon/phoenix-soc/argus_read.py`](payload/opt/daemon/phoenix-soc/argus_read.py) | Fixed read-only Fleet/ingest inventory and bounded retained-PCAP extraction. |
| [`opt/daemon/phoenix-soc/soc_api.py`](payload/opt/daemon/phoenix-soc/soc_api.py) | Authenticated handlers; the HTTP process never executes SSH or capture commands. |
| [`opt/daemon/phoenix-soc/soc_worker.py`](payload/opt/daemon/phoenix-soc/soc_worker.py) | Worker implementation; review its main entry point and dependencies |
| [`opt/daemon/phoenix-tools/core.py`](payload/opt/daemon/phoenix-tools/core.py) | Bounded inventory-backed Nmap jobs. No shell, user flags, DNS or NSE. |
| [`opt/daemon/phoenix-tools/diagnostics.py`](payload/opt/daemon/phoenix-tools/diagnostics.py) | Bounded, credential-free diagnostics of registered service endpoints only. |
| [`opt/daemon/phoenix-tools/engines.py`](payload/opt/daemon/phoenix-tools/engines.py) | Fixed, unprivileged scanner commands and bounded result projections. |
| [`opt/daemon/phoenix-tools/evidence.py`](payload/opt/daemon/phoenix-tools/evidence.py) | Correlate existing inspection receipts by exact registered address; no scans. |
| [`opt/daemon/phoenix-tools/index.html`](payload/opt/daemon/phoenix-tools/index.html) | Browser interface or stylesheet |

The [inventory provider](providers/inventory/README.md) connects the core `infrastructure_inventory.py` and `inventory_transport.py` to its fixed remote `reader.py`. `build_reader.py` verifies the embedded schema matches the remote code. Its [configuration-backup implementation](providers/inventory/config-backup/README.md) preserves the reader and enforces current coverage in the model. Bootstrap and activation are separate from the read-only API; missing identities stay unavailable.


[Configured service observations](providers/service-directory/README.md) connect the exact collector and catalog to the Services API, Atlas and model. The package includes the actual two-minute calendar, protected catalog/output schema, dedicated fresh-host identity and separate configured/unconfigured acceptance.


## R69.12 configuration and recovery inputs

- [Network definitions](providers/network-definitions/README.md): strict site schema/atomic installer, actual configuration example, pure renderer and exact embedded build verification.
- [Protected identity recovery](../enterprise-runtime-acceptance/rotating-restores/IDENTITY-RECOVERY.md): actual corrected probe, bounded observer template/launcher, publisher correlation, native installation and rollback.
- [Platform inventory](../platform-inventory/README.md): verified OS/kernel/resource allocation and fixed read-only collectors; role-rebuild gaps remain explicit.


[`restore_projection.py`](payload/opt/daemon/phoenix/api/restore_projection.py) is the pure fixed-field recovery projection and identity correlation used by the fixed reader and local collector. [Build, trust boundaries and operations](providers/inventory/RESTORE.md).

## Functional observation producer

[Standalone installer, explicit transport, templates and acceptance](providers/functional/README.md) with [canonical source and tests](../monitoring/functional-assurance/README.md). Broader workflow observer import is removed; its own existing jobs remain separate.


## R69.13 package change evidence

The current browser payload includes the [recurring native integrity context](../monitoring/package-change-context/README.md): actual source, pinned public certificate reference, component installer, strict collector boundary, exact deployment/rollback commands and dated live acceptance. Reconstruct that producer and its existing reference owner to obtain real data. Installing only the read-only Phoenix web payload does not produce a healthy integrity result. Earlier dated R69.12 component and isolated acceptance records remain historical.


## R69.14 current-configuration producer

[Native source, exact configuration checks, current collector, unchanged units, component installers, commands, failure and rollback](../monitoring/current-configuration/README.md). The current browser payload presents real read-only results; reconstruct the native producer and protected transport to populate it. Dated prior acceptance remains separate from full-environment rebuilding.

## Scheduled-workflow producer

[Actual observer, source pins and fresh-install inputs](providers/automation/README.md) are separate from the API/UI payload. Runtime private configuration, credentials and historical health are not source inputs. The observer retains the existing seven-day target and reports security findings separately from workflow execution.

## Freshness guardian producer

[Current guardian source and exact rebuild inputs](providers/freshness/README.md) include the shared 21-contract registry, profile, units/sandbox, native owned-unit acceptance and rollback. No runtime history, credentials or old healthy state is a source input.

## Guardian watchdog

[Current watchdog implementation and commands](providers/watchdog/README.md) include deliberate activation, supervisor/API authority distinction, native owned-unit proof and preserved recovery history.

## Controller metrics and independent consumer

[Current source and exact rebuild inputs](providers/metrics/README.md) include the protected profile, bounded reads/metrics, shared source pins, access contract, service/sandbox, native CLI, current MON job/rules and rollback. Complete MON and upstream-producer provisioning remain separate.

## Fresh-OS component acceptance from Git

[Executable offline case](acceptance/offline/README.md): actual full-hierarchy archive, authenticated package cache, isolated creation, real local session/denial checks, four current source placements, metrics proof, scoped cleanup, tests and explicit missing objectives. This is not complete production data/key/authority rebuilding.

## Fresh API recovery acceptance — November 4

[Transport source and activation/rollback](providers/watchdog/README.md) and [actual isolated receipt](acceptance/offline/verification-api-recovery-20261104.json) cover verified TLS liveness, healthy no-op, real minute-timer recovery and live-but-unresponsive API recovery on the exact-Git NIC-free candidate. The existing local HTTP read boundary is intentional and remains; an incorrect rejection expectation was corrected transparently. Original failed receipts, graceful guest/seed cleanup, unchanged production API/source/observer and full-rebuild limits are explicit. Source masthead/JavaScript declares R69.14, matching production; the stale R69.12 index label is corrected. Complete clean-OS browser/runtime acceptance is not certified by this API proof.
