# Architecture reference

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

This guide follows physical connectivity, runtime placement, data movement and operational authority. The physical foundation below incorporates the accepted Forge-02 installation and cluster integration. Earlier hardware/OS observations retain their own dates; the 24–25 October guest table is a scoped snapshot. Diagrams show documented relationships; they are not live firewall acceptance or throughput measurements.

> Use the linked system handbooks for configuration, connections, scripts, decisions and operation. The physical table includes both Forge hosts. The workload table retains its collection date and node scope; it is not a fresh cluster total. [Connection register](../infrastructure/connections.md) · [Automation walkthroughs](../reference/automation.md) · [Current status](../CURRENT-STATUS.md).

## 1. The physical foundation

| System | Recorded hardware / platform | Actual responsibility | Inspectable evidence |
|---|---|---|---|
| [Forge-01](../infrastructure/forge-01.md) | Dell R630; 2 × Xeon E5-2690 v4; 28 cores / 56 threads; about 252 GiB OS-visible memory; Proxmox VE 9.2.21 / Debian 13 | Guest compute, local infrastructure boot storage, backup execution and isolated restore tests | [Platform collection](../inventory/README.md), [dated guest allocation](../../evidence/2026-10-24-topology/guest-inventory.json), [compute runbook](../infrastructure/forge.md) |
| [Forge-02](../infrastructure/forge-02.md) | Dell R430; 2 × Xeon E5-2690 v3; 24 cores / 48 threads; recorded 192 GB ECC memory; Proxmox 9.2.21 / Debian 13; PERC virtual disk with ext4/LVM | Second joined compute host, local thin VM storage; two active 1 Gb LACP members; no automatic guest HA | [Installation and hardware](../runbooks/forge-02-proxmox-installation.md), [cluster](../runbooks/forge-cluster-quorum.md), [actual active bond](../../implementations/proxmox/rebuild-inventory/bond-verification.json) |
| [Arrakis](../infrastructure/arrakis.md) | Dell R730xd; 2 × Xeon E5-2698 v3; 32 cores / 64 threads; about 252 GiB OS-visible memory; TrueNAS 25.10.7 | Production shared storage and encrypted datasets; two six-disk RAIDZ2 data vdevs recorded; hosts QUORUM-01 cluster witness | [Platform receipt](../inventory/core-platforms.json), [storage design](../infrastructure/storage.md), [accepted cutover](../../assessments/arrakis-encryption-migration/FINAL-CUTOVER.md) |
| [Caladan](../infrastructure/caladan.md) | 2 × Xeon E5-2630; 12 cores / 24 threads; about 130 GiB OS-visible memory; TrueNAS 25.10.7 | Encrypted storage, recovery copies and workload-specific datasets; eleven 4 TB drives in one RAIDZ3 vdev recorded | [Platform receipt](../inventory/core-platforms.json), [storage and recovery](../infrastructure/storage.md#caladan) |
| [RelayX](../infrastructure/relayx.md) | MikroTik CRS354; 48 × 1 Gb, four 10 Gb SFP+, two 40 Gb QSFP+ capabilities | VLAN switching, NAS/compute connectivity, LACP and TAP/mirror transport | [Switch implementation and limits](../infrastructure/relayx.md), [fresh Forge port evidence](../../evidence/2026-10-24-topology/forge-path-evidence.json) |
| [Cerberus](../infrastructure/cerberus.md) | OPNsense; recorded i7-8550U / eight visible logical CPUs / about 32 GiB memory | Routing/firewall policy, WireGuard access, provider egress policy, DNS and appliance monitoring | [Dated platform evidence](../../implementations/privilege-module-audit/enterprise-platforms.json), [routing and protected paths](../infrastructure/cerberus.md) |

OS-visible memory is not an installed-DIMM inventory. Versions are dated observations, not vendor-latest claims. Caladan's DMI manufacturer/model were absent; a chassis model is not guessed. Unprovisioned spare servers are not included as operating capacity.

## 2. Physical storage transport

[![Verified Forge, RelayX and NAS connection diagram](../diagrams/storage-paths.svg)](../diagrams/storage-paths.svg)

**Forge-01 is physically connected.** Its host storage VLAN interface is `vmbr0.80`; its parent is bridge `vmbr0`; the physical bridge member is `nic5`. RelayX dynamically learned that physical NIC on `sfp-sfpplus4`, VLAN 80. Both ends reported 10 Gb, with full duplex on the switch and hardware offload on that bridge port. The port admits tagged frames. This replaces the earlier documentation's dotted-line-only representation.

Configured Forge stores were inspected directly: `ISO`, `BACKUP` and `VM` use NFS; `backup-caladan` and `lab-baselines-caladan` use CIFS/SMB. Every inspected server route uses `vmbr0.80` without a gateway hop. These storage packets are switched locally through RelayX; they do not traverse Cerberus simply because Cerberus manages routed networks. Protocol evidence does not by itself establish encryption of every share.

Arrakis's current collector observes `eno1 → vlan80`, carrier up at 10 Gb; its dated port mapping is `sfp-sfpplus3`. Caladan's current collector observes four 1 Gb distributing LACP members, with recorded mappings `eno4/ether35`, `eno1/ether36`, `eno3/ether39`, `eno2/ether40`. The NAS mappings retain their original verification dates. Caladan's aggregate supports multiple flows; it does not turn one ordinary transfer into 4 Gb/s.

[Forge route and switch evidence](../../evidence/2026-10-24-topology/forge-path-evidence.json) · [configured storage routes](../../evidence/2026-10-24-topology/storage-routes.json) · [NAS observation receipt](../../evidence/2026-10-24-topology/nas-evidence.json) · [collector and UI implementation](../../automation/storage-network/README.md).

Forge-02 follows `eno1/eno2 → bond0 → vmbr0 → vmbr0.80`, through RelayX ether42/ether41. Two active 1 Gb LACP members are accepted. Read-only ISO/recovery mounts are node-scoped; wider guest VLAN transport and writable shared-store coordination are not implied. [Forge-02 handbook](../infrastructure/forge-02.md) · [connection evidence](../infrastructure/connections.md).

## 3. Network responsibilities and boundaries

```mermaid
flowchart TB
    Operator[Operator Wi-Fi or remote access] --> WG[Protected management WireGuard]
    WG --> C[Cerberus / OPNsense]
    ISP[Internet] --- C
    C --> VPN[Proton provider egress]
    C --- X[RelayX VLAN switching]
    X --- MGMT[Management VLAN 80 / control and appliances]
    X --- APP[Enterprise media services VLAN 20]
    X --- DMZ[DMZ VLAN 70 / acquisition and web roles]
    X --- RANGE[Range VLAN 60]
    F1[Forge-01 virtual bridge vmbr2] --- SBX[Host-local Sandbox VLAN 160]
    F2[Forge-02 virtual bridge vmbr2] --- SBX2[Separate host-local Sandbox segment]
    K[Kali dual-attached guest] -.-> RANGE
    K -.-> SBX
    X --> TAP[Recorded TAP / mirror transport]
    TAP --> ARGUS[Argus passive capture]
```

This diagram identifies attachment and routing responsibilities, not an allow-all reachability matrix. Enterprise is an operational role spanning infrastructure and selected production applications; it is not synonymous with one VLAN. A Range-named VM can have a management attachment, and the current inventory makes that visible rather than deriving isolation from a name.

The management tunnel, home-client tunnel, tester assignment and outbound provider tunnel serve different purposes. Provider switching preserves the management configuration and gates acquisition separately from ordinary Internet fallback. [Exact activation sequence, rollback and protected-path tests](../../automation/proton-activation/README.md) · [recovery validation](../../automation/proton-activation/RECOVERY-VALIDATION.md). Website exceptions are bounded address-based policy, not HTTPS decryption or universal CDN bypass.

## 4. Workload placement and resource allocation

The 24–25 October inventory recorded **41 VM records**, including **11 running guests** on Forge-01 and **three templates**. Forge-02 was empty in that snapshot; a later running guest is recorded in the [runtime-check outcome](../../assessments/full-infrastructure-restart/README.md). These counts are not current cluster totals. Other records include exercise guests, offline root CA, canary/rehearsal systems and retained recovery guests. A record is not proof of a useful active service. [24 October inventory](../../evidence/2026-10-24-topology/guest-inventory.json), [25 October two-node resource/OS evidence](../../implementations/proxmox/rebuild-inventory/README.md).

| Running role at collection | Recorded vCPU / memory allocation | Recorded platform and responsibilities |
|---|---|---|
| ARGUS-01 | 16 vCPU / 62.6 GiB configured | Security Onion appliance on recorded Oracle Linux 9.8 base; capture, detections, search and Enterprise Fleet |
| DAEMON-WAZUH-01 | 4 vCPU / 8 GiB | Recorded Rocky Linux 9.8; Wazuh manager/indexer/dashboard and host assessment |
| DAEMON-CTRL-01 | 4 vCPU / 8 GiB | Debian 13; Phoenix API/UI, collectors, bounded workers and cached evidence |
| DAEMON-MON-1 | 2 vCPU / 4 GiB | Debian 13; Prometheus, Grafana and Alertmanager; docs also call this MON |
| DAEMON-LOG-01 | 2 vCPU / 2 GiB | Debian 13; centralized source-attributed log reception/forwarding |
| DAEMON-CA-ISSUING | 2 vCPU / 2 GiB | Debian 13; issuing CA, service identity and certificate dependencies |
| PLEX-01 | 16 vCPU / 16 GiB | Rocky Linux 10.2; playback/library service |
| MEDIA-OPS-01 | 4 vCPU / 8 GiB | Rocky Linux 10.2; Seerr, Radarr, Sonarr and Prowlarr |
| MEDIA-DOWNLOAD-01 | 4 vCPU / 8 GiB | Rocky Linux 10.2; acquisition/staging and SABnzbd |
| daemon-ops-01 | 2 vCPU / 4 GiB | Debian 13; authorized operations execution |
| DAEMON-GIT-01 | 4 vCPU / 8 GiB | Debian 13; isolated publication workspace and GitHub workflow |

Resource allocations are shared-host assignments, not dedicated physical cores. OS evidence is [22 October platform collection](../../implementations/privilege-module-audit/enterprise-platforms.json), superseded for media kernels by the [23 October delta](../../implementations/media-kernel-remediation/platform-delta.json). Retained recovery guests are not an active HA cluster. The [Range guide](range.md) covers the remaining exercise roles and actual VLAN attachments.

## 5. Security visibility has several independent paths

```mermaid
flowchart LR
    Traffic[Observed traffic] --> Mirror[RelayX TAP / mirror]
    Mirror --> SO[Argus / Security Onion]
    Appliance[Cerberus / RelayX / NAS logs] --> LOG[LOG receivers and source attribution]
    LOG --> SO
    Hosts[Enterprise endpoints] --> Fleet[Elastic Agent / Fleet]
    Fleet --> SO
    Hosts --> W[Wazuh agents and manager]
    W --> WI[Wazuh inventory and alert indexes]
    SO --> IOC[Bounded IOC queries and correlation]
    SO --> P[Phoenix coverage and investigations]
    WI --> P
    IOC --> P
    MON[MON metrics and local notifications] --> P
```

The same endpoint can have Wazuh and Elastic roles. Agentless appliances are described by their logging destination and evidence, not fictitious Fleet enrollment. Network capture does not establish endpoint-agent coverage, and duplicated forwarded logs are not independent observations.

**Concrete accepted work:** manager inventory synchronization recovered 445 package identities at its dated checkpoint; recurring collection compares all twelve collected/indexed counts. Privilege, identity, network-metadata and command-audit probes have separate local → manager → index receipts. Ten Linux guards now provide recurring identity-matched delivery markers into Security Onion. The latest eleven-host passive package assessment used a fresh database and the reviewed scanner artifact. These are scoped results, not a claim that every event type or vulnerability is covered.

[Security services and PKI](../infrastructure/security.md) · [inventory repair source/tests](../../implementations/inventory-consistency/README.md) · [delivery source and acceptance](../../implementations/enterprise-delivery-proof/README.md) · [latest runtime/audit acceptance](../../implementations/enterprise-runtime-acceptance/README.md) · [workbench and packet evidence](security-workbench.md).

## 6. Phoenix is the integration layer

```mermaid
sequenceDiagram
    participant U as Authenticated operator
    participant API as Phoenix API
    participant C as Cached observations
    participant Q as Protected request queue
    participant W as Scoped worker or broker
    participant T as Target platform
    U->>API: Select system, evidence or permitted action
    API->>C: Read bounded data with timestamps and provenance
    C-->>U: Details, gaps, current or stale state
    U->>API: Submit explicitly supported operation
    API->>Q: Validate and publish bounded request
    W->>Q: Claim work with scope and conflict checks
    W->>T: Native action with prerequisite gates
    T-->>W: Actual outcome
    W->>C: Receipt, checks, limitations and audit result
    API-->>U: Explain success, failure or hold
```

Collectors are separated from page loads. Privileged execution is separated from the web identity. Workspaces include overview/bandwidth attribution, observed Atlas and design views, systems/services, coverage, Security Onion investigations, packet export/local CyberChef, scans, protected paths/VPN profiles, operations/recovery, media, Range exercises and records/work queue. [Workspace-to-source map](../infrastructure/phoenix.md) and [evidence map](evidence-map.md) give direct implementation links.

The published Phoenix guide records release work through R69, including cluster inventory, node-aware workflows and guarded host updates. See the [Phoenix guide](../infrastructure/phoenix.md) and [R69 source/acceptance](../../implementations/proxmox/hypervisor-updates/README.md). Backend maintenance does not automatically imply a new frontend version. Full clean Phoenix bootstrap and complete source/configuration separation remain unfinished under the rebuild issue.

## 7. Media is a dependency pipeline, not one VM

```mermaid
flowchart LR
    R[Seerr request] --> A[Radarr / Sonarr catalogue and policy]
    I[Prowlarr indexer integration] --> A
    A --> D[SABnzbd acquisition and staging]
    Gate[Provider VPN / recovery / capacity gates] --> D
    D --> V[Completion / file / scan / stability checks]
    V --> M[Import and destination verification]
    M --> NAS[Shared media storage]
    NAS --> P[Plex indexing and playback]
    TV[Reviewed public live-TV sources] --> P
    D --> PH[Phoenix queue and dependency evidence]
    M --> PH
    P --> PH
```

Media Operations owns request/catalog integration; Downloads owns acquisition/staging; Plex owns library/playback. Indexers and Usenet transport are separate services. Completed download, accepted import, library indexing and successful playback are different gates. Acquisition is held on provider failure even where ordinary Internet traffic may fall back.

Source publication covers [bandwidth correlation](../../implementations/phoenix-bandwidth-activity/README.md), [signature updates](../../automation/media-signature-updates/README.md), [guarded updates](../../automation/internet-update-readiness/README.md), [media boot/OS acceptance](../../implementations/media-kernel-remediation/README.md) and [Seerr navigation repair](../../implementations/seerr-navigation-recovery/README.md). The entire media provisioning/import/IPTV implementation is not yet an independently reproducible Git package. Runtime content, accounts and provider material are excluded.

## 8. Recovery and unattended maintenance

```mermaid
flowchart LR
    Source[Production data and guest disks] --> Backup[Workload-specific backups / snapshots]
    Backup --> Copy[Encrypted recovery copies]
    Copy --> Meta[Identity / age / capacity / job checks]
    Meta --> Restore[Isolated disposable restore]
    Restore --> Local[Boot and selected service verification]
    Local --> Review[Separate integration or cutover acceptance]
    Review --> Cleanup[Ownership-checked cleanup and receipt]
```

Arrakis encrypted migration, production cutover and retirement of the old plaintext trees are accepted completed work. Daily recovery and retention continue. Current backup policy is five active Enterprise/production-DMZ copies, fewer purpose-based exercise copies and protected exceptions. [Retention source and recovery limits](../../implementations/workload-backup-retention/README.md) · [retirement gates](../../implementations/verified-original-retirement/README.md) · [rolling recovery](../../implementations/rolling-recovery-retention/README.md).

Updates have native scheduled owners and prerequisites: vendor-origin/package checks, valid recovery evidence, maintenance/idle conditions, serialized execution and post-change acceptance. Package installation, running-kernel activation and replaced shared-library activation are independent observations. Cerberus and RelayX firmware remain manual. [Update register](../infrastructure/system-updates.md) · [actual latest staged activation worker](../../implementations/enterprise-runtime-acceptance/README.md).

The lab has two joined Forge compute hosts and an Arrakis-hosted quorum witness, with automatic guest failover disabled. No installed UPS or accepted independent offline recovery destination is recorded. Copies in the same physical environment do not establish site resilience. A clean full-environment rebuild from Git remains an objective, not a completed capability.

Related: [Project home](../../README.md) · [Claim-to-evidence register](evidence-map.md) · [Range](range.md) · [Implementation entry point](../IMPLEMENTATION.md)
