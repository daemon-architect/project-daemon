# Project DAEMON

**A cybersecurity home lab with a production control plane, a segregated training estate, shared storage, a media pipeline and an evidence-driven command center.**

[Architecture and actual system roles](docs/showcase/architecture.md) · [Implementation and proof](docs/showcase/evidence-map.md) · [Explore the full Range](docs/showcase/range.md) · [Current delivery status](docs/CURRENT-STATUS.md)

DAEMON integrates Proxmox, TrueNAS, MikroTik, OPNsense, Security Onion, Wazuh, private PKI, Prometheus/Grafana and a custom interface called **Phoenix**. Its engineering focus is the dependency between systems: where traffic goes, which service owns an action, whether evidence actually arrived, and what must pass before a change or recovery is accepted.

## The environment, at a glance

| Layer | What is actually here | Inspect it |
|---|---|---|
| Physical compute | Forge-01, Dell R630, 28 physical cores / 56 threads; current hypervisor inventory has 41 VM records, 11 running and 3 templates | [Hardware, guest allocations and roles](docs/showcase/architecture.md#1-the-physical-foundation) |
| Shared storage | Arrakis production storage and Caladan encrypted storage/recovery; distinct RAIDZ2/RAIDZ3 layouts and workload policies | [Storage paths and protocols](docs/showcase/architecture.md#2-physical-storage-transport) |
| Network | RelayX VLAN switching and storage/TAP transport; Cerberus routed policy and separate management/provider VPN functions | [Network boundaries](docs/showcase/architecture.md#3-network-responsibilities-and-boundaries) |
| Security visibility | Argus network/host evidence, Enterprise Wazuh, source-attributed LOG, MON metrics, internal certificate identities | [Collection and detection paths](docs/showcase/architecture.md#5-security-visibility-has-several-independent-paths) |
| Control and automation | Phoenix observations, bounded workers, operation receipts, update gates, recovery verification and visible task records | [Control flow](docs/showcase/architecture.md#6-phoenix-is-the-integration-layer) |
| Training | Windows/Linux/BSD roles, Kali, deliberately vulnerable targets, ten-category OWASP fixtures, separate lab detection and recovery foundations | [Range systems and exercise walkthrough](docs/showcase/range.md) |
| Media | Separate Plex, request/catalog and download guests; storage-aware acquisition, verification, indexing and playback | [Pipeline and published implementation](docs/showcase/architecture.md#7-media-is-a-dependency-pipeline-not-one-vm) |

Guest counts are a **24 October 2026 observation**, not an always-running target or a count of physical machines. Hardware/OS receipts retain their individual dates. [Raw allowlisted inventory](evidence/2026-10-24-topology/guest-inventory.json) · [Platform versions and collection method](docs/inventory/README.md).

## See the connected lab

[![Project DAEMON architecture map](docs/screenshots/daemon-public-master.png)](docs/screenshots/daemon-public-master.png)

[Open the full-size architecture map](docs/screenshots/daemon-public-master.png) · [Read its recorded scope](docs/showcase/network-map.md). This is a dated architecture illustration; the evidence-backed guide below provides current observations and explicit limits.

### Storage paths, explained

[![Forge physical bridge and NIC path through RelayX to Arrakis and Caladan](docs/diagrams/storage-paths.svg)](docs/diagrams/storage-paths.svg)

Forge's verified physical path is **`vmbr0.80 → vmbr0 → nic5 → RelayX sfp-sfpplus4`**, with a negotiated **10 Gb/s full-duplex** link. Configured network stores route over tagged VLAN 80 without a gateway hop. Arrakis has a 10 Gb/s path; Caladan has four 1Gb/s LACP members. The latter is aggregate capacity across flows, not a 4Gb/s single transfer. [Exact route, switch correlation, NAS observations and protocol evidence](docs/showcase/architecture.md#2-physical-storage-transport).

## What an operator can actually do

### Follow an event from packet or host to a conclusion

A TAP/mirror observation, forwarded appliance log and endpoint-agent event are different evidence paths. Phoenix exposes source coverage, freshness, registration and indexing separately. Investigations retain the matching reason—such as exact flow context or a DNS association—and preserve references to the source records. Bounded packet exports and local CyberChef support analysis without making an unsupported automatic compromise verdict.

**Inspect the work:** [Security Onion workbench](docs/showcase/security-workbench.md) · [IOC worker and tests](automation/investigations/README.md) · [packet evidence broker](automation/packet-evidence/README.md) · [inventory consistency repair](implementations/inventory-consistency/README.md).

### Make a controlled change and verify its effect

Phoenix's web identity reads cached observations and submits validated requests. Separate workers/brokers carry out scoped actions and publish receipts. Update eligibility, package installation, a running kernel and an activated shared library are distinct states. Scheduled owners keep checking without requiring an interactive assistant.

**Inspect the work:** [Request-to-result sequence](docs/infrastructure/phoenix.md#request-and-evidence-flow) · [native update gates](automation/internet-update-readiness/README.md) · [actual staged activation worker and acceptance](implementations/enterprise-runtime-acceptance/README.md) · [work queue and release discipline](automation/phoenix-work-queue/README.md).

### Learn, test a fix and recover an exercise

The Range contains more than BSD. Windows identity/workstation roles, Linux application/database/file roles, Kali and vulnerable Sandbox targets support a broader training estate. The delivered OWASP administrator pilot supports briefings, hints, normal/abuse tests, evidence timelines, predefined teaching fixes and session reset/stop. Lab Wazuh has a separately verified synthetic event path. BSD adds PF/TLS and ZFS/jail foundations.

**Inspect the work:** [Complete Range guide and actual attachments](docs/showcase/range.md) · [ten-category source, runbook and tests](automation/range-exercises/README.md) · [live lifecycle receipt](evidence/range-exercises/live-verification.json) · [scoped Nmap controls](automation/scanner-environments/README.md). Delegated learners and fully network-facing scenarios remain unfinished.

### Explain storage pressure, bandwidth and media dependencies

Seerr requests, Radarr/Sonarr catalog state, Prowlarr indexers, SABnzbd acquisition, staging verification, shared storage and Plex playback form a chain. Phoenix can show where that chain is held and correlate a high-bandwidth interval with matching application history. An import is not automatically proof of indexing or playback; likely download attribution does not account for every WAN byte.

**Inspect the work:** [Media dependency diagram](docs/showcase/architecture.md#7-media-is-a-dependency-pipeline-not-one-vm) · [bandwidth correlator, exact limits and tests](implementations/phoenix-bandwidth-activity/README.md) · [signature automation](automation/media-signature-updates/README.md) · [native media update/boot acceptance](implementations/media-kernel-remediation/README.md).

### Test recovery rather than count backup files

The project completed encrypted Arrakis cutover and guarded plaintext retirement. Recovery work checks archive identity, storage capacity and concurrent jobs, then uses isolated disposable guests for selected boot/service tests. Different retention policies apply to production and training workloads. A backup, an isolated boot and whole-environment restoration remain separate claims.

**Inspect the work:** [Production recovery](assessments/arrakis-encryption-migration/PRODUCTION-RECOVERY.md) · [retirement source and gates](implementations/verified-original-retirement/README.md) · [retention policy and worker](implementations/workload-backup-retention/README.md) · [restore commands and isolation verifier](implementations/enterprise-runtime-acceptance/RESTORE-RUNBOOK.md).

## Engineering results with inspectable proof

| Problem | Implemented response | Evidence |
|---|---|---|
| Package collection existed but indexing was incomplete | Repaired manager synchronization and added recurring count/identity checks | [Source, native diagnosis, tests and real R63 screenshot](implementations/inventory-consistency/README.md) |
| An agent appeared healthy without proof its logs arrived | Rate-limited markers, source-identity matching, expiry and explicit missing-data states | [Ten-host scheduled delivery implementation](implementations/enterprise-delivery-proof/README.md) |
| Updated libraries were still mapped by running processes | Existing observer exposes activation debt; gated service/guest maintenance activates fixes | [Nine accepted guest cycles; Forge 23→1, CTRL 1→0; one operations guest pending](implementations/enterprise-runtime-acceptance/verification.json) |
| Shared storage was shown as an unexplained dotted dependency | Correlated host NIC, bridge/VLAN route and physical switch port | [Fresh physical-path evidence](evidence/2026-10-24-topology/forge-path-evidence.json) |
| Generic backup pruning and migration holds obscured usable capacity | Workload-specific retention, verified copy identity and separately accepted retirement | [Retention](implementations/workload-backup-retention/README.md) · [recovery chain](implementations/update-recovery-chain/README.md) |
| Mobile navigation and evidence controls hid information | R60 labels, R61 wrapping, R62 priority evidence and R63 inventory consistency | [Current release/acceptance register](docs/CURRENT-STATUS.md) |

[Full capability-to-source-and-result register](docs/showcase/evidence-map.md) · [All checked-in implementation components](docs/showcase/component-index.md) · [Actual dated screenshot gallery](docs/screenshots/README.md).

## Where to go next

| Reader | Direct starting point |
|---|---|
| Understand the full network | [Architecture, system roles, resources and workflow diagrams](docs/showcase/architecture.md) |
| Explore the Range | [Windows/Linux/BSD workloads, OWASP, lab detection, scanning and recovery](docs/showcase/range.md) |
| Review the engineering | [Evidence map](docs/showcase/evidence-map.md) and [decisions/tradeoffs](docs/showcase/engineering.md) |
| Inspect a particular machine | [Forge](docs/infrastructure/forge.md) · [Arrakis/Caladan](docs/infrastructure/storage.md) · [RelayX](docs/infrastructure/relayx.md) · [Cerberus](docs/infrastructure/cerberus.md) |
| Inspect a platform | [Phoenix](docs/infrastructure/phoenix.md) · [Security services](docs/infrastructure/security.md) · [Operations](docs/infrastructure/operations.md) · [Updates](docs/infrastructure/system-updates.md) |
| Rebuild or extend a component | [Implementation/runbook index](docs/IMPLEMENTATION.md) · [Source component catalogue](docs/showcase/component-index.md) |
| Check completion and remaining work | [Current delivery status](docs/CURRENT-STATUS.md) · [Project tracking](docs/PROJECT-TRACKING.md) |

## Current acceptance and remaining engineering

Arrakis encrypted migration and original retirement are complete. Phoenix's latest recorded deployed frontend release is **R63**; backend maintenance receipts are tracked separately. The project has substantial executable source, runbooks and component acceptance, but **a complete clean environment rebuild from Git has not passed**.

Remaining work includes full bootstrap/configuration separation, the current operations guest's independent activation path, broader role-aware security hardening, sustained capture-capacity verification, appliance-specific event coverage, maintained isolated scanner origins and delegated/network-facing Range workflows. Some simulator, media and appliance implementation still needs curated publication. [Exact documentation gaps](docs/showcase/evidence-map.md#documentation-gaps-that-are-still-real).

This is one primary compute host with shared-site storage. No installed UPS or accepted independent offline recovery destination is claimed. Configuration scores are not compliance certification; successful probes are not universal coverage. Documentation distinguishes current observation, dated acceptance, recorded capability and planned work.

## Publication and operating boundaries

WAN/VPN addresses, credentials, API keys, private keys, tokens, recovery material, raw captures, personal media and unreviewed appliance exports are excluded from Git—even in the private repository. Publication follows an explicitly reviewed diff and pull request. Production operations are not run by GitHub Actions.

AI tools assisted the engineering. The published investigation and maintenance workflows are deterministic code with bounded authority; undocumented runtime model inference and autonomous compromise verdicts are not claimed. [Publication procedure](docs/showcase/maintenance.md).
