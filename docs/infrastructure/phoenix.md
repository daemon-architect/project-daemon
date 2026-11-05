# Phoenix / CTRL — the operator's entry point

November5 dated follow-up: [current clean-OS acceptance](../../implementations/phoenix-clean-install/acceptance/offline/verification-current-20261105.json) passes all 14 factory steps and real API recovery; the [reusable lease-bound browser tool](../../implementations/phoenix-clean-install/acceptance/offline/BROWSER-ACCEPTANCE.md) passes 28 actual desktop/mobile views for R69.18. Exact source, immutable image lock, private-input placeholders, commands and guarded cleanup are published. The NIC-free fixture keeps its original wait-online finding/zero counter and held provider policies. Fresh-host bootstrap, actual provider/authority enrollment, whole-environment reconstruction/restore, remaining integrity/vulnerability review and original sustained observation are separate unfinished gates.

CurrentR69.18: [source-order-independent work records](../../implementations/phoenix-records-ordering/README.md) makes both latest-work views current while retaining theR69.17trust/retry andR69.16native model capabilities. Actual desktop/mobile and native default installer/rollback checks pass. Complete source and guarded reconstruction/rollback are linked directly.

Current November5 follow-up: [trust-policy evidence and bounded automatic reference recovery](../../implementations/monitoring/trust-and-reference/README.md), with complete native source, exact install/operations/rollback, public-pin schema, dependency order and actual PhoenixR69.17desktop/mobile acceptance. Native Wazuh confidence is now above0.7;12per-host entities are initialized for13configured agents. Original integrity findings and remaining vendor/rebuild/observation gates remain explicit; earlier entries retain their dated context.

Current November 5 follow-up: [native Enterprise Wazuh behaviour models](../../implementations/wazuh-anomaly/README.md), Phoenix R69.16 read-only model evidence and [complete 13-host package coverage](../../implementations/enterprise-package-coverage/README.md). Exact component source, versions, schemas, commands, units, acceptance, permission/training limits and rollback are linked directly. Models remain learning and isolated full-environment acceptance remains in progress.

Current November 4 follow-up: [Wi-Fi identity and operator scan assessment](../../implementations/wireless-assessment/README.md), Phoenix R69.15, and [scoped critical fixes / vendor-held NAS mitigation](../../implementations/maintenance/critical-remediation-20261104/README.md) supersede older dated snapshots for these components. Actual source, prerequisites, commands, tests, failure limits and rollback are linked directly. Full-environment acceptance remains in progress.

**Current interface: R69.14, verified 3 November 2026.** [Current configuration details and complete native/collector/rebuild inputs](../../implementations/monitoring/current-configuration/README.md). Existing daily owners validate local unit definitions, official antivirus updates, account-file permissions and saved boot-entry metadata; original security findings remain.

**Dated R69.13 interface acceptance, 3 November 2026.** [Recurring signed-package and updater evidence, actual source and commands](../../implementations/monitoring/package-change-context/README.md). All 39 current functional checks pass and the workflow observer reports zero failed/unavailable checks. The obsolete migration-only installation hold was released after its separate acceptance; ordinary per-run safety gates remain. Earlier release and isolated acceptance entries below retain their dated scope.

> **Dated implementation acceptance — 1 November 2026, Phoenix R69.12:** [Fresh Debian controller source, configuration templates and commands](../../implementations/phoenix-clean-install/README.md). The [restricted recovery feed](../../implementations/phoenix-clean-install/providers/inventory/RESTORE.md) passed 68 isolated native checks, all 103 application source hashes, actual candidate reboot, browser views and cleanup. Production natural cycles, restricted authority, encrypted configuration inputs, 32 functional checks and desktop/mobile details passed separately. Remaining upstream producers, operational-provider authority, whole-environment reconstruction and sustained unattended acceptance remain in progress. Host kernel activation and the installation hold retain their existing maintenance gates.




[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

> **Documentation reconciled 28 October 2026 UTC:** Published release records extend through R69.3, including cluster inventory and guarded hypervisor updates. Node-aware inventory, console and terminal routing have separate follow-up acceptance. See the dated source and results below; this documentation review is not a fresh deployment check.

Phoenix joins observations from independent infrastructure systems and exposes guarded workflows. CTRL hosts its API, collectors and coordination components. The interface is designed to explain what a number means, where evidence came from, how fresh it is, and what action is actually permitted.


[System connections](connections.md) · [Automation walkthroughs](../reference/automation.md) · [Architecture decisions](../decisions/README.md#phoenix-and-automation)

## What an operator can do, and how it is implemented

| Workspace / workflow | Visible result and operator action | Implementation, evidence and limitations |
|---|---|---|
| Overview / availability | Inspect service and network status, dependencies and reasons for degraded state | [Capability map](../showcase/capabilities.md); a stale collector is not healthy availability |
| Network Atlas | Filter environments, expand topology, select systems and inspect connection evidence | [Observed Atlas](../screenshots/phoenix-atlas.png), [physical storage paths and current evidence](../showcase/architecture.md#2-physical-storage-transport); observed topology is distinct from design/rollout views |
| Systems and Services | Navigate by machine/service purpose and open authorized management links | [Services screenshot](../screenshots/phoenix-services.png); reachability and certificate trust are separate checks |
| Focused system context | Carry a system selection into coverage and network evidence | [Context-flow source](../../automation/phoenix-context-flow/README.md) and [navigation implementation](../../automation/phoenix-navigation-coverage/README.md) |
| Security coverage | Expand endpoint registration, collection, indexing and vulnerability details | [Assurance implementation](../../automation/enterprise-security-assurance/README.md); connected does not mean compliant |
| Security Onion workbench | Drill into evidence, run permitted investigations and inspect packet-export results | [Workbench dossier](../showcase/security-workbench.md), [packet broker](../../automation/packet-evidence/README.md) |
| Network scans | Choose environment and targets, inspect profiles and execution results | [Scanner environment controls](../../automation/scanner-environments/README.md); selected scope must still pass execution authorization |
| Provider VPN controls | Upload, select and activate saved profiles with progress and rollback reporting | [Activation implementation](../../automation/proton-activation/README.md); upload and activation are distinct |
| Operations / recovery | Inspect requests, outcomes, dependency failures and isolated restore evidence | [Engineering decisions](../showcase/engineering.md), [recovery receipt](../../evidence/recovery-and-media-20261015.json) |
| Range exercises | Launch supported training scenarios, observe evidence, apply a teaching fix and verify | [Exercise source and tests](../../automation/range-exercises/README.md); fixture behavior and real log evidence are labeled separately |
| Records | Reach curated project documentation, tasks and Git | Publication is reviewed, not an automatic dump of private operations state |

## Request and evidence flow

```mermaid
sequenceDiagram
    participant U as Authenticated operator
    participant P as Phoenix API
    participant Q as Protected request queue
    participant W as Scoped worker / broker
    participant S as Target system
    participant E as Result and audit evidence
    U->>P: Select permitted action and target
    P->>P: Validate identity, action schema and scope
    P->>Q: Atomically publish bounded request
    W->>Q: Claim authorized work
    W->>S: Execute supported operation with gates
    S-->>W: Native result
    W->>E: Record outcome and verification limits
    P->>E: Read cached result
    P-->>U: Show state, explanation and evidence
```

This is the shared architecture pattern, not a guarantee that every feature uses identical endpoints. Each linked module documents its actual boundary and acceptance. Console/terminal brokers create privileged operational sessions and are not opened merely to obtain screenshots.

## Performance and interaction decisions

Collectors run outside ordinary page loads. Cached, bounded results carry observation times and expiry. A timed-out or stale source must become unknown/degraded rather than retaining a reassuring old green state. Detail overlays stay near the operator's current focus, preserve scroll and support dismissal without forcing a jump to the bottom of the page. Refreshes should not collapse active controls.

No new framework or extra dashboard poller was needed for the recorded switch/detection integration: its bounded state is folded into the existing model. Automated browser checks covered desktop and mobile layouts, authentication boundaries, preserved expansion and expiry behavior. Their dates and limits matter more than an unqualified claim of a fast interface.

## Reading the evidence

Use the source module to understand implementation, the receipt to understand what was tested, and the current dashboard to understand present state. A screenshot is a historical observation. A successful isolated test does not prove production failover. Phoenix exposes uncertainty so the operator can decide what needs deeper inspection.

## Storage and update evidence added 18 October 2026

[Shared storage paths](../../automation/storage-network/README.md) connect both NAS systems to RelayX in one pane. [Enterprise update readiness](../../automation/internet-update-readiness/README.md) connects schedules, permits, recovery gates, results and pending reboots to Operate and Records. Both include actual implementation fragments and genuine screenshots.

## Recovered startup and authentication implementation

[Actual deployed helpers, effective unit/drop-in structure and reconstruction prerequisites](../../implementations/phoenix-startup-recovery/README.md) are now published. Eight drop-ins override the root base unit: the effective API and running process use phoenix-web. Six offline authentication/broker checks passed; full handler and clean-install acceptance remain separate.

## Actual HTTP access boundary

The [recovered handler policy and twelve offline checks](../../implementations/phoenix-access-recovery/README.md) distinguish public page assets, session-protected remote API reads, required mutation headers and the narrow plaintext loopback read exception. Passing the initial boundary does not authorize every downstream action. No production policy was changed by recovery.

## R64 media cleanup and recovered browser client

R64 adds [guarded Plex orphan cleanup](../../implementations/plex-orphan-cleanup/README.md), a thirty-minute timer and measured storage results. Initial live execution found candidates but removed nothing during the mandatory confirmation gate. The [browser API client](../../implementations/phoenix-client-recovery/README.md) is also recovered with seventeen offline checks. Full source/config separation and isolated installation remain incomplete.

## Fixed-action staging bridge

The [deployed broker, client, attribution helper and units](../../implementations/phoenix-broker-recovery/README.md) now have twelve isolated boundary checks. The runbook traces socket permissions, peer credentials, action dispatch and the independent coordinator boundary. Existing staging worker configuration separation remains a reconstruction dependency.

## Task-board persistence

The [recovered records module](../../implementations/phoenix-records-recovery/README.md) includes twelve temporary-state tests and exact persistence, conflict, audit and rollback behavior. It documents power-loss and optional conflict-check limits; no production task contents are exported.

## R65 durable task records

[Deployed R65](../../implementations/phoenix-records-hardening/README.md) flushes task data and audit writes, rejects symlink temporary files and requires HTTP edit revisions. Seventeen isolated tests and live desktop/mobile acceptance passed. Earlier recovery source remains historical.

## Evidence and Range API implementation

The [environment, investigation, exercise and recovery bundle](../../implementations/phoenix-evidence-recovery/README.md) publishes four deployed modules, a workflow diagram, exact routes/data dependencies and sixteen isolated checks. It distinguishes freshness thresholds from collection schedules, queue acceptance from execution and detection from compromise.

## Scanner implementation and maintenance

The [recovered scanner bundle](../../implementations/phoenix-scanner-recovery/README.md) includes catalogue/API/worker, Nmap/Nuclei/Trivy command construction, diagnostics, evidence correlation, maintenance scripts and actual units/drop-ins. Fifteen offline tests pass. The guide separates maintenance activation, queued inspection and proven coverage.

## R66 scanner evidence dialogs

[Current scanner UI source](../../implementations/phoenix-scanner-ui/README.md) opens evidence at the current viewport with Close/Escape/backdrop dismissal and preserved selections. Fourteen offline tests and live existing-history desktop/mobile checks passed without submitting operations or restarting services.

## Scanner acquisition evidence

[Engine provenance](../../implementations/phoenix-scanner-provenance/README.md) now records installed hashes and version receipts, the original acquisition source, and its limitations. This closes the identity evidence gap without claiming a production-ready pinned installer.

## R67 coverage freshness and cluster visibility

[The deployed freshness watchdog](../../implementations/phoenix-coverage-freshness/README.md) checks evidence and schedules every minute, queues bounded collector recovery and exposes results in Security coverage. [The DAEMON cluster](../runbooks/forge-cluster-quorum.md) and its Arrakis-hosted witness are represented with current vote counts and dependency evidence; guest HA remains disabled. Significant environment changes now explicitly require updating and verifying affected Phoenix views before completion.

## R68 cluster inventory

This historical R68 implementation added physical resource and storage observations for the then-configured compute hosts. Current deployment and policy use Forge-01; current inventory supersedes that historical scope. [Source, controller installer, tests, acceptance and rollback](../../implementations/phoenix-cluster-inventory/README.md) are included. Existing guest controls are preserved; this does not enable automatic guest failover or complete clean-install acceptance.

## R69 guarded hypervisor updates

[The actual implementation and rebuild runbook](../../implementations/proxmox/hypervisor-updates/README.md) provide gated updates for the approved hypervisor, fresh recovery gates, independently verified encrypted configuration copies, five-minute observations and bounded collector recovery. Updates shows the enabled schedule, dated installation results and installed/running kernels separately. The first cycle found no eligible package changes and preserved guest states. Forge-01 kernel activation remains planned; no automatic reboot or HA is implied.

## Cluster guest inventory routing

Guest configuration and address collection now resolve the actual owning host. All 41 existing guest configurations and prior address observations were preserved in live acceptance. [Implementation, installer, tests and rollback](../../implementations/phoenix-node-inventory/README.md). This inventory change does not authorize migrations or imply automatic failover.

## Console and terminal transport

The current console and terminal sources are included in the [clean installation package](../../implementations/phoenix-clean-install/BROKERS.md). The published fresh-host path deliberately starts with an empty provider map and read-only web mode. Live provider identities, guest-owner acceptance and graphical/serial session verification remain explicit prerequisites before operations can be enabled.

## Dynamic RelayX health evidence

Operate → Traffic paths → Detection and switch health now displays native observer version, reported ports and Caladan member/carrier counts in the existing expandable RelayX detail. [Actual collector template, native units, parser, tests, screenshot and source-to-index acceptance](../../implementations/relayx-health/README.md). Stale, legacy or inconsistent membership cannot pass. No frontend version was invented for this collector-only change; existing capture-loss/canary results remain independent.


**Observer scheduling:** Eleven reporting jobs retain their original 30/60/180-second cadences through persistent calendar overrides after enabled timers were found elapsed with no next run. Require a future deadline, advancing receipts and actual native completions; enabled state alone is insufficient. The current source, dependency scope, deployment, rollback and bounded evidence are [documented together](../../implementations/monitoring/observer-calendar-recovery/README.md). Full reboot and long-term unattended acceptance remain separate.

## R69.2 boot and archive recovery evidence

Security coverage → Unattended operation → Boot and storage recovery shows each approved Enterprise boot decision, the native one-minute cadence, the five-minute collection cadence, and the last real LOG archive completion. Missing, invalid and stale evidence stays unavailable. The live UI check also found and fixed an absent-action-history array error that prevented the Security Coverage page from finishing. [Actual source, R69.1→R69.2 installer, dependencies, real desktop/mobile captures and bounded acceptance](../../implementations/monitoring/enterprise-boot-recovery/README.md). No new poller, framework or API restart was introduced; no cold boot or client playback was triggered.


## R69.3 consistent release identity

[Actual shared version renderer, exact upgrade, screenshot and browser evidence](../../implementations/phoenix-release-identity/README.md) distinguish the deployed UI from the historical Git source snapshot. The existing API and task data remain unchanged. The native boot worker also now publishes only completed decision lists, avoiding a collector race without concealing failures or extending freshness.


[Inventory reconstruction and authority](../../implementations/phoenix-clean-install/providers/inventory/README.md): the web reader has no SSH credentials; a separate unprivileged native collector reaches only the fixed hypervisor provider. The consumer path, observation timestamp, failure retention, restore records and topology remain coherent. Dated deployed Atlas, native timer, forced-command/forwarding and encrypted backup checks are linked with exact source and installation inputs.


[Services: source, configuration and rebuild](../../implementations/phoenix-clean-install/providers/service-directory/README.md). Current guest identity requires fresh inventory; retained stale data stays unknown. Ten old setup descriptions were corrected without changing endpoints, firewall rules, scope or holds. The fresh provider uses a dedicated identity and explicit endpoint/DNS peers; deployed production identity remains unchanged.


## Recovery evidence — R69.11

[Schedule-aware metadata verifier](../../implementations/rolling-recovery-retention/README.md) publishes the expected snapshot, active/completed jobs, deadline and failure category to **Source status → Caladan link observation**. No data or replication schedule changed. Live desktop/mobile acceptance is separate from the historical clean-install acceptance; complete provider reconstruction remains in progress.


## Atlas definitions and identity recovery — R69.12

[Exact site schema, installer, renderer/build, tests and deployed views](../../implementations/phoenix-clean-install/providers/network-definitions/README.md) · [Current protected-identity restore, publisher correlation, installation and rollback](../../implementations/enterprise-runtime-acceptance/rotating-restores/IDENTITY-RECOVERY.md) · [Verified platform/resource inventory and collectors](../../implementations/platform-inventory/README.md). Configuration, actual observation, protected-backup recovery and fresh-source installation have separate evidence; complete reconstruction remains in progress.


## Restricted recovery observation provider

[Exact source, fresh build, trust boundaries, expiry checks, migration and rollback](../../implementations/phoenix-clean-install/providers/inventory/RESTORE.md) consolidate recovery status into the existing restricted inventory RPC and minute cadence. The duplicate general-management SSH publisher is now disabled after verified dedicated output. [Production acceptance](../../implementations/phoenix-clean-install/providers/inventory/verification-recovery-deployed-20261101.json) and [exact-Git isolated acceptance](../../implementations/phoenix-clean-install/providers/inventory/verification-recovery-clean-20261101.json) passed their separate gates. Remaining producer/action reconstruction and whole-environment acceptance are still in progress.

## Functional producer reconstruction

[Canonical source, explicit transport, fresh staging, guarded upgrade, verification and rollback](../../implementations/phoenix-clean-install/providers/functional/README.md) removed the general-observer import dependency and preserved the then-current 32-check cohort and timer; the November maintenance receipt verifies the later 39-check deployed cohort. The [dated clean and production acceptance](../../implementations/phoenix-clean-install/providers/functional/README.md) verifies the corrected configured writer, 88 native lifecycle checks, 106 runtime hashes, actual reboot/cleanup, later natural production cycles and desktop/mobile views. Existing source-key authority is retained, not represented as server-enforced read-only access.


## November 2 maintenance and recovery

[Actual source, protected schemas, commands and dated receipts](../../implementations/maintenance/environment-update-restart/README.md) cover the eleven signed OS transactions, verified infrastructure/guest reboots and postboot repairs. The first acceptance failed and remains in history. The [verification-only follow-up](../../implementations/maintenance/environment-update-restart/verification-followup.json) passed all 39 functional checks with zero workflow failures and all twelve monitored systems reachable after the VPN and scheduled watchlist recovered. Seven mounts, original guest power choices and the exact original update hold were preserved. Three original integrity findings remain. Vendor appliance/application maintenance, clean whole-environment reconstruction and sustained autonomy retain their explicit limits.
