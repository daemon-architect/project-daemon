<div align="center">

**Build and operate:** [commands, operating systems, source files and rebuild coverage](docs/IMPLEMENTATION.md).

# PROJECT DAEMON
### A cyber range. An observed enterprise. A command center built to operate both.

**Architecture · Detection engineering · Automation · Recovery · Operator experience**

Built and maintained by **Anansi**.

[Explore the capabilities](docs/showcase/capabilities.md) · [Case studies](docs/showcase/case-studies.md) · [Engineering decisions](docs/showcase/engineering.md) · [Delivery record](docs/showcase/delivery-record.md) · [Screenshot gallery](docs/screenshots/README.md)

</div>

---

Project DAEMON is a working home-lab engineering project: physical compute and storage, segmented environments, network and endpoint security monitoring, private PKI, automated operations, and a custom web command center called **Phoenix**. It also supports a media platform whose acquisition, processing, verification, cleanup, and playback dependencies are visible to the operator.

The objective is practical: **understand what is happening, inspect the evidence, perform a bounded action, and verify the result.** The lab is also a place to rehearse failures and build security exercises without treating production infrastructure as disposable.

This repository is the project's showcase and technical documentation home. It contains curated implementation evidence—not a raw export of private operations notes. Documentation distinguishes deployed capabilities, historical acceptance results, and unfinished work.

**[Current delivery status — reviewed 22 October 2026](docs/CURRENT-STATUS.md)** · [Delivery board](https://github.com/users/daemon-architect/projects/1)

Encryption migration and controller replacement are complete. Phoenix is at **R62**. Configuration hardening, unattended update acceptance and full rebuild reproducibility remain in progress; see the evidence-backed status index.

## The connected lab

[![Project DAEMON architecture map: physical infrastructure, security platforms, storage dependencies, media workflows and isolated exercise environments](docs/screenshots/daemon-public-master.png)](docs/screenshots/daemon-public-master.png)

**[Open the full-size map](docs/screenshots/daemon-public-master.png) · [Read the paths and explore the implementation](docs/showcase/network-map.md)**

*October 2026 architecture snapshot. Follow the network, storage, application, logging, metrics and trust paths from physical hardware to the services it supports. This illustration is documentation, not a live health or security assessment.*

## Understand the infrastructure

Every system page explains **purpose → implementation → analysis tools → operating checks → evidence → recovery limits**.

| Compute | Storage | Network | Security and operations |
|---|---|---|---|
| [Forge-01](docs/infrastructure/forge.md) | [Arrakis](docs/infrastructure/storage.md#arrakis) | [RelayX](docs/infrastructure/relayx.md) | [Argus, Wazuh, LOG, MON and PKI](docs/infrastructure/security.md) |
| [Phoenix / CTRL](docs/infrastructure/phoenix.md) | [Caladan](docs/infrastructure/storage.md#caladan) | [Cerberus](docs/infrastructure/cerberus.md) | [Scheduled operations](docs/infrastructure/operations.md) |

[Start with the infrastructure map](docs/infrastructure/README.md) · [Inspect the evidence register](docs/infrastructure/evidence.md)

## System and application updates

**Phoenix now has a dedicated Updates workspace:** [schedules, results, holds and implementation](automation/internet-update-readiness/README.md#dedicated-updates-workspace--18-october-2026).

[Update policy, schedules and verification](docs/infrastructure/system-updates.md) explains the guarded Enterprise package rollout, media OS updates, native application updaters, Seerr deployment checks, appliance exclusions and pending reboot/acceptance work. It separates recurring automation from one-time repairs.

## Recent engineering delivery

[Shared RelayX / Arrakis / Caladan paths](automation/storage-network/README.md) and [autonomous update readiness](automation/internet-update-readiness/README.md): deployed source, live screenshots, exact freshness rules, operating checks, maintenance gates and honest verification limits.

[Ten-category OWASP exercises and protected Proton operations](docs/showcase/range-and-vpn.md): inspectable source, eighteen new offline tests, live acceptance receipts, and a reviewed historical exercise screenshot. Provider profile activation subsequently passed a live user-selected switch; full Range integration and some recovery acceptance remain unfinished. See the [current activation record](automation/proton-activation/README.md).

## See the environment

![Phoenix observed Atlas: Enterprise, Range, Sandbox and DMZ](docs/screenshots/phoenix-atlas.png)

*The actual deployed Atlas, captured 15 October 2026. Environment membership and observed power/reachability are visible together. A green dot is an observation, not a security certification.*

| Area | What has been built |
|---|---|
| **Phoenix** | A dark operations interface with topology, dependencies, service access, telemetry, investigations, guarded operations, recovery evidence, media workflows, and project records. |
| **Enterprise** | Proxmox compute, TrueNAS storage, OPNsense routing, MikroTik switching, PKI, monitoring, logging, and security platforms. |
| **Security visibility** | Passive traffic analysis, DNS/connection/firewall context, endpoint telemetry, detection-health checks, and source freshness. |
| **Range & Sandbox** | Separate exercise environments, Windows/Linux/BSD workloads, baseline/recovery mechanisms, traffic simulation, and isolated service foundations. |
| **Autonomous operations** | Scheduled collectors, certificate renewal, scoped updates, capacity protection, import verification, backup checks, and bounded investigation jobs. |
| **Media** | Plex, Seerr, Sonarr, Radarr, Prowlarr and SABnzbd, with dedicated staging, delivery checks, VPN-dependent acquisition controls, and public live-TV feeds. |

## Follow an operator workflow

**An alert appears → inspect related evidence.** Phoenix groups alert observations, links exact-flow and DNS context, and shows where each association came from. New scheduled IOC investigations gather historical Security Onion records and publish bounded results with source references. Missing endpoint coverage remains visible.

**A service fails → inspect its dependencies.** The environment model connects workloads, storage, network paths, and services. Powered-off exercise systems are distinguished from unavailable production services; stale collectors cannot silently report healthy systems.

**A change is needed → submit a guarded operation.** The browser submits a bounded request. Separate workers and authenticated brokers handle permitted actions, record results, and preserve an audit trail. This is not an unrestricted web shell.

**A backup completes → test whether it restores.** Isolated restore checks boot selected copies without network interfaces and check local services. Phoenix distinguishes a backup file from a tested restore and makes the limits explicit.

**A download finishes → verify delivery and reclaim staging.** Processing, import, verification, and cleanup are separate stages. Checkpointed work avoids repeating completed copies; staging deletion depends on delivery evidence and safety policy.

[Walk through the complete capability map →](docs/showcase/capabilities.md)

## Security analysis in the real interface

![Automated investigation and source evidence](docs/screenshots/phoenix-investigations.png)

*The worker collected related records and reported an inconclusive result with explicit limits. Evidence gathering is automated; uncertainty is not hidden.*

## Architecture at a glance

```mermaid
flowchart TB
    Operator[Authorized operator] --> Phoenix[Phoenix command center]
    Phoenix --> Read[Cached collectors and evidence APIs]
    Phoenix --> Queue[Guarded request inbox]
    Queue --> Worker[Independent operation workers]
    Phoenix --> Brokers[Authenticated console and terminal brokers]
    Read --> Compute[Forge / Proxmox]
    Read --> Storage[Arrakis and Caladan / TrueNAS]
    Read --> Network[Cerberus / OPNsense and RelayX / MikroTik]
    Read --> Security[Argus / Security Onion and Enterprise Wazuh]
    Read --> Media[Plex and media services]
    Worker --> Compute
    Brokers --> Compute
    Compute --> Enterprise[Enterprise workloads]
    Compute --> Range[Range exercises]
    Compute --> Sandbox[Sandbox workloads]
    Compute --> DMZ[DMZ workloads]
```

*Logical responsibilities and integrations; arrows do not represent a complete firewall rule set or unrestricted network reachability.*

## Enterprise security visibility

![Security Onion coverage in Phoenix](docs/screenshots/phoenix-soc-coverage.png)

*Agent registration, host logging and network observations are tracked separately. [Explore the workbench and packet-evidence implementation →](docs/showcase/security-workbench.md)*

## Engineering you can inspect

- **Protected management access:** preserve the operator's management VPN path through routing and firewall changes.
- **Bounded collectors:** cached reads, explicit freshness, capped payloads and timeouts; remote collection is kept out of ordinary page requests.
- **Privilege separation:** a dedicated web identity, protected request/result ownership, and separate broker authorization.
- **Evidence-aware security:** source severity is not a compromise verdict; forwarded duplicates are not independent corroboration.
- **Recovery beyond backup counts:** isolated boot tests, service checks, ownership checks, and cleanup receipts.
- **Storage-aware automation:** dedicated staging, progress checkpoints, verified reclamation, and explicit dependency mapping.
- **Honest networking:** four 1 Gb LACP members mean aggregate capacity across flows—not a 4 Gb single connection.

[Read the decisions and tradeoffs →](docs/showcase/engineering.md)

## Selected verified outcomes

| Outcome | Evidence and limits |
|---|---|
| **Enterprise TLS logging** | The recorded migration delivered nine unique source tests exactly once; invalid identities and plaintext paths were tested. This proves those test deliveries, not every event's completeness. |
| **Phoenix operations security** | Recorded acceptance checks cover unauthenticated denial, broker credential separation, guarded requests, and a dedicated unprivileged web identity. |
| **Isolated recovery** | MON backup restore booted without network interfaces; Grafana, Prometheus and Alertmanager were checked locally. This is not whole-environment failover. |
| **Media cleanup repair** | A repeated-copy checkpoint bug was corrected; one verified job reclaimed **23.47 GB** of staging while preserving library copies. |
| **Public IPTV** | **16 channels** passed source/tuner checks after adding NHK WORLD-JAPAN; guide entries are generic live blocks, not full programme schedules. |
| **Automated IOC evidence** | Scheduled read-only investigations are live; the latest UI verification found **23 enriched cases**. Results are bounded and are not automatic malware verdicts. |
| **Responsive investigation UI** | Authenticated live-browser tests passed at **1600, 1280 and 390 px**, with no JavaScript errors in those checks. |

These are dated implementation/acceptance observations, not continuous service guarantees. [Delivery record and evidence status →](docs/showcase/delivery-record.md)

## Storage paths, explained

![Observed Caladan LACP and logical storage paths](docs/screenshots/caladan-storage-paths.png)

*Four negotiated 1 Gb links connect RelayX and Caladan. The dotted Forge line represents logical storage access, not a live physical link-health indicator. Sensitive address text is redacted.*

## Operations and recovery

![Operations intelligence and current attention items](docs/screenshots/phoenix-operations.png)

*Dependencies and measured symptoms lead to inspectable evidence. Warnings remain visible in the showcase because identifying gaps is part of the work.*

[View the capability screenshots →](docs/screenshots/README.md)

## Where to go next

For a specific machine, start at the [system and capability index](docs/infrastructure/README.md). Each page links directly to its implementation and evidence.

| Reader | Start here |
|---|---|
| Evaluating the project | [Capabilities and operator walkthroughs](docs/showcase/capabilities.md) |
| Reviewing engineering decisions | [Architecture, constraints and tradeoffs](docs/showcase/engineering.md) |
| Checking what actually shipped | [Delivery record](docs/showcase/delivery-record.md) |
| Exploring the Range | [BSD architecture](docs/architecture/range-bsd.md) and [service foundations](docs/runbooks/range-jail-foundations.md) |
| Reviewing recovery evidence | [Verification receipts](evidence/) |
| Viewing the real interface | [Screenshot gallery](docs/screenshots/README.md) |
| Operating or extending the lab | [Runbooks](docs/runbooks/) · [Automation](automation/) · [Tests](tests/) |

## Current development

Historical Wazuh queries for IOC investigations, stronger playbook-specific conclusions, remaining BSD service workflows, sensor capture-loss work, and a broader reviewed screenshot gallery remain active. High-quality PS5 playback still needs resolution; the server CPU increase did not establish a fix. A GTX 1660 SUPER has been acquired for a possible Plex acceleration upgrade; installation and performance acceptance remain pending. Encryption migration takes precedence over unrelated operational changes.

Some capabilities are documented from dated implementation records while their source and receipts are still being curated into this repository. Links and the delivery record identify the evidence level; the repository does not yet contain a complete rebuild package.

## Security and publication policy

No WAN/VPN addresses, credentials, API keys, private keys, recovery material, raw packet captures, personal media, or unreviewed appliance exports belong here—even while this repository is private. Images and text are reviewed before publication. Production actions are not executed from GitHub Actions.

AI tools assisted engineering and documentation. The investigation workflow described here uses **deterministic code and rules**; it does not claim autonomous model inference, guaranteed malware attribution, or a breach-proof network.

## Contributing and operating boundaries

Use a topic branch and pull request. Review the staged content for secrets and accuracy. Tests and documentation checks must not execute production operations. This repository is not a credential store or an unattended deployment channel.

[Publication acceptance and maintenance procedure](docs/showcase/maintenance.md) explains what is complete, what is intentionally excluded, and how to update this showcase safely.


Latest implementation: [Guarded Proton activation and Wi-Fi exceptions](automation/proton-activation/README.md), including source snapshots, tests, rollback design and explicit live-test limits.


## Phoenix work queue and versioned releases

Manage pending work in **Records → Work queue**. [Implementation, acceptance and release discipline](automation/phoenix-work-queue/README.md) describes the current **Phoenix R55** release and its retained-build history. Fingerprints identify deployed code; complete reproducible source coverage remains in progress. [RelayX security review](assessments/relayx/security-review-20261018.md) records required manual maintenance.
