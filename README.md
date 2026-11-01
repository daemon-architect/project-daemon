# Project DAEMON

Network & Infrastructure

A home lab for everyday services and cybersecurity exercises. Cerberus and RelayX handle routing and switching. Forge-01 runs the virtual machines; Arrakis and Caladan provide storage. Phoenix brings service checks, security events and supported operations into one interface.

[![Project DAEMON — Network & Infrastructure](docs/diagrams/daemon-network-architecture.svg)](docs/showcase/network-map.md)

**[Network map](docs/showcase/network-map.md) · [Systems](docs/infrastructure/README.md) · [Services](docs/showcase/network-capabilities.md) · [Build & operate](docs/IMPLEMENTATION.md) · [Status](docs/CURRENT-STATUS.md)**

## Open a system

[**Cerberus**](docs/infrastructure/cerberus.md) · [**RelayX**](docs/infrastructure/relayx.md) · [**Forge-01**](docs/infrastructure/forge-01.md) · [**Arrakis**](docs/infrastructure/arrakis.md) · [**Caladan**](docs/infrastructure/caladan.md) · [**Phoenix**](docs/infrastructure/phoenix.md)

Each handbook connects the hardware and configuration to its consumers, scripts, design decisions, operating checks and recovery evidence. Follow [a connection](docs/infrastructure/connections.md), [an automation workflow](docs/reference/automation.md), or [a decision](docs/decisions/README.md) directly.

## Build Phoenix

The [fresh-controller installation](implementations/phoenix-clean-install/README.md) links the actual API, interface, workers, protected configuration templates, commands and acceptance evidence. [Functional checks](implementations/monitoring/functional-assurance/README.md) verify application responses and indexed log delivery; [isolated restore tests](implementations/enterprise-runtime-acceptance/rotating-restores/README.md) verify bounded recovery separately. Deployment and reconstruction acceptance are distinguished.

## Explore

| Area | What is here | Details |
|---|---|---|
| Network | Physical ports, VLANs, LACP, routing and VPN paths | [Connections and protocols](docs/showcase/network-map-reference.md) |
| Compute | Forge-01 virtualization and its storage dependencies | [Hosts and cluster](docs/infrastructure/forge.md) |
| Storage | Production shares, encrypted datasets, backups and recovery copies | [Arrakis and Caladan](docs/infrastructure/storage.md) |
| Phoenix | Network Atlas, service checks, investigations, consoles and operation results | [Interface and implementation](docs/infrastructure/phoenix.md) |
| Security | Security Onion, Wazuh, centralized logs, metrics and delivery checks | [Monitoring](docs/infrastructure/security.md) |
| Range & Sandbox | Windows/AD, Linux, application servers, BSD, vulnerable targets and exercises | [Range guide](docs/showcase/range.md) |
| Media | Requests, downloads, file checks, import, indexing and Plex playback | [Media services](docs/showcase/network-capabilities.md#media) |
| Automation | Scheduled checks, guarded updates, bounded recovery and retained results | [Operations](docs/infrastructure/operations.md) |

[How to follow and use the implementation](docs/reference/reading-the-repository.md) explains source files, runbooks, tests, receipts and safe command execution with Caladan and Cerberus examples.

## Implementation

Start with [Build & operate](docs/IMPLEMENTATION.md) for component source and runbooks. The [source catalogue](docs/showcase/component-index.md) lists scripts and tests. The [verification index](docs/showcase/evidence-map.md) links claims to dated results. [Screenshots](docs/screenshots/README.md) show the deployed interface at their recorded dates.

The repository is intended to support rebuilding the environment. **A complete rebuild from Git has not yet passed.** Component deployment and restore results do not establish whole-environment recovery.

## Current work

Unattended operation is the main priority: independent checks, bounded recovery, accurate failure reporting and sustained acceptance. Security/integrity reviews, dependency remediation and full rebuild acceptance remain open. The two-host cluster is established; automatic guest failover is not enabled. The Arrakis encryption migration and original-data retirement are complete.

[Current status and remaining work](docs/CURRENT-STATUS.md) · [Dated delivery history](docs/delivery-history.md) · [Project tracking](docs/PROJECT-TRACKING.md)

The diagrams are configuration snapshots. Individual observations and tests keep their dates; nothing here implies that every service is currently healthy. Addresses and secrets are excluded. AI assisted development and documentation; source, checks and limitations are available for review.
