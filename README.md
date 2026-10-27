# Project DAEMON

**Build a network. Observe what it does. Test what happens when it breaks.**

DAEMON is a cybersecurity home lab built around a custom command center, **Phoenix**. It connects physical compute and storage, segmented training environments, layered security monitoring, guarded automation and a working media pipeline. This repository explains the design and exposes the code, deployment inputs and evidence behind it.

**[Start here](docs/README.md)** · [Architecture](docs/showcase/architecture.md) · [Source and verification](docs/showcase/evidence-map.md) · [Current status](docs/CURRENT-STATUS.md)

[![Project DAEMON network architecture](docs/diagrams/daemon-network-architecture.svg)](docs/diagrams/daemon-network-architecture.svg)

*Open the image for the full-size map. This is a dated architecture illustration; [its scope](docs/showcase/network-map.md) and [current topology observations](evidence/2026-10-24-topology/README.md) are documented separately.*

## Explore the environment

| Area | What makes it interesting | Go deeper |
|---|---|---|
| **Architecture** | Physical switching, storage transport and explicit trust boundaries | [Diagrams, dependencies and resources](docs/showcase/architecture.md) |
| **Systems** | Forge compute, Arrakis/Caladan storage, RelayX switching and Cerberus routing | [Machine-by-machine guides](docs/infrastructure/README.md) |
| **Phoenix** | Investigations, source health, consoles, guarded actions and dated result receipts | [Implementation and control flow](docs/infrastructure/phoenix.md) |
| **Security** | Network evidence, host events, verified delivery, configuration checks and bounded investigation | [Detection and coverage](docs/infrastructure/security.md) |
| **Range** | Windows, Linux and BSD roles; vulnerable targets; OWASP exercises; lab detection and reset | [Complete training estate](docs/showcase/range.md) |
| **Automation** | Scheduled owners, update/recovery gates, bounded workers and explicit failure states | [70 source components](docs/showcase/component-index.md) |
| **Recovery** | Backup identity checks, isolation controls, restore verification and workload retention | [Deployment and recovery runbooks](docs/runbooks/README.md) |
| **Media** | Requests through acquisition, staging, verification, indexing and playback | [Pipeline and dependencies](docs/showcase/architecture.md#7-media-is-a-dependency-pipeline-not-one-vm) |

## Follow the actual connections

[![Forge through RelayX to Arrakis and Caladan](docs/diagrams/storage-paths.svg)](docs/diagrams/storage-paths.svg)

Forge's verified storage route is **`vmbr0.80 → vmbr0 → nic5 → RelayX sfp-sfpplus4`**, negotiated at **10 Gb/s full duplex**. Arrakis has a 10 Gb/s path; Caladan has four 1 Gb/s LACP members. Aggregate LACP capacity does not make one transfer 4 Gb/s. [Physical observations, protocols and dated mapping limits](docs/showcase/architecture.md#2-physical-storage-transport).

## Inspect the engineering

| Question | Implementation and proof |
|---|---|
| Did an endpoint's log actually arrive? | [Scheduled markers, identity matching and verified index delivery](implementations/enterprise-delivery-proof/README.md) |
| Why does a dashboard count disagree with the underlying system? | [Software inventory reconciliation, tests and actual Phoenix capture](implementations/inventory-consistency/README.md) |
| Did an installed update become the running software? | [Gated runtime activation, nine guest cycles and remaining activation debt](implementations/enterprise-runtime-acceptance/README.md) |
| What explains an unusual bandwidth interval? | [Application-history correlation, attribution limits and tests](implementations/phoenix-bandwidth-activity/README.md) |
| Can an exercise be tested, fixed and reset? | [Ten-category OWASP fixture implementation and lifecycle evidence](automation/range-exercises/README.md) |
| Does a backup boot safely away from production? | [Isolation verifier, acceptance checks and restore runbook](implementations/enterprise-runtime-acceptance/RESTORE-RUNBOOK.md) |

[Full evidence map](docs/showcase/evidence-map.md) · [Engineering case studies](docs/showcase/case-studies.md) · [Dated screenshots](docs/screenshots/README.md) · [Rebuild inputs](docs/IMPLEMENTATION.md)

## State of the project

The 24 October 2026 inventory records **41 VM definitions, 11 running guests and three templates** on Forge. These are dated observations, not a promise of current uptime. Phoenix's recorded frontend release is **R63**. Arrakis encrypted migration and original retirement are complete.

Component source and acceptance are published, but **a clean rebuild of the entire environment from Git has not passed**. Remaining work includes bootstrap/configuration separation, broader role-aware security hardening, sustained capture-capacity verification, isolated scanner origins and delegated/network-facing Range workflows. [Accepted work and remaining gates](docs/CURRENT-STATUS.md) · [Documentation gaps](docs/showcase/evidence-map.md#documentation-gaps-that-are-still-real) · [Project tracking](docs/PROJECT-TRACKING.md).

This is a home lab with a primary compute host, not a claim of full site redundancy or breach-proof operation. Screenshots and receipts retain their dates. AI assisted development; published investigation and maintenance workflows are deterministic automation unless a concrete model integration is explicitly documented.

## Follow the work

Use [current status](docs/CURRENT-STATUS.md) for accepted outcomes, [project tracking](docs/PROJECT-TRACKING.md) for work in progress and the [implementation catalogue](docs/showcase/component-index.md) for code. Historical delivery narratives live in the [archive](docs/archive/README.md), separate from current guidance.

[Documentation standard](docs/MAINTAINING.md) · [Publication and sanitization procedure](docs/showcase/maintenance.md). Credentials, WAN/VPN addresses and sensitive operational material are excluded. Production operations do not run through GitHub Actions.

Latest deployed Phoenix release: **R69.1** — [guarded hypervisor updates and visible results](implementations/proxmox/hypervisor-updates/README.md). Earlier **R68.1** — [cluster-wide physical host and storage inventory](implementations/phoenix-cluster-inventory/README.md). [Rebuild contract](docs/REBUILD-CONTRACT.md). Earlier **R67** — [autonomous security coverage freshness](implementations/phoenix-coverage-freshness/README.md). The [two-host DAEMON cluster](docs/runbooks/forge-cluster-quorum.md) is operational with an independent witness. Earlier **R66** — [scanner evidence dialogs and recovered interface](implementations/phoenix-scanner-ui/README.md). [R65 task durability](implementations/phoenix-records-hardening/README.md) remains active. [R64 media cleanup](implementations/plex-orphan-cleanup/README.md) remains active. Earlier receipts retain their original release labels.
