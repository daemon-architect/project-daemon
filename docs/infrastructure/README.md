# The infrastructure behind Project DAEMON

Start with the [complete architecture and actual system roles](../showcase/architecture.md), then use the [evidence map](../showcase/evidence-map.md) for direct source and result links. The [Range guide](../showcase/range.md) covers the full training estate.


[Project home](../../README.md) · [Evidence register](evidence.md) · [Operations schedule](operations.md)

Phoenix is the operator interface. Compute, storage, switching, routing, identity, telemetry and recovery are separate systems with separate failure modes. This guide explains those systems directly: what each provides, how it works, where the implementation can be inspected, and what the evidence does **not** establish.

## Choose a system or capability

| System / capability | What it provides | Implementation and decisions |
|---|---|---|
| **Forge-01** | Proxmox virtual compute; local infrastructure boot disks; backup and isolated recovery execution | [Compute, workload placement and recovery](forge.md) |
| **Arrakis** | Shared storage and original production datasets; source of the staged encryption migration | [Pool layout, dependencies and migration gates](storage.md#arrakis) |
| **Caladan** | Encrypted RAIDZ3 storage; backup copies, media capacity, archives and recovery staging | [Datasets, quotas, maintenance and recovery](storage.md#caladan) |
| **RelayX** | VLAN switching, LACP storage links, TAP/mirror forwarding and switch health | [Ports, control-plane protection and detection path](relayx.md) |
| **Cerberus** | Routing, firewall policy, protected management VPN and provider VPN steering | [Trust boundaries, switching profiles and failure policy](cerberus.md) |
| **Argus / Security Onion** | Passive network evidence, endpoint Fleet visibility, indexed investigations and packet evidence | [Detection pipeline and operator analysis](security.md#argus--security-onion) |
| **Enterprise Wazuh** | Host logging, security configuration evidence, agent coverage and package findings | [Coverage, recovery and assessment](security.md#enterprise-wazuh) |
| **LOG, MON and PKI** | Attributed log transport, metrics/alerts, certificate identity and renewal | [Shared enterprise services](security.md#shared-enterprise-services) |
| **Phoenix / CTRL** | Cached evidence, topology, service directory, investigation tools and guarded actions | [Operator workflow and implementation map](phoenix.md) |
| **Range and Sandbox** | Isolated exercises, BSD services, baselines, recovery and telemetry validation | [Complete Range and exercise implementation](../showcase/range.md) · [BSD design](../architecture/range-bsd.md) |
| **System and application updates** | Guarded package rollout, application release checks and deliberate appliance maintenance | [Policy, schedules, verification and gaps](system-updates.md) |
| **Scheduled operations** | Health collection, bounded repair, package assessment and restore eligibility | [Who runs what, how often, and under which gates](operations.md) |

## How the systems depend on one another

```mermaid
flowchart TB
    User[Authorized operator] --> C[Cerberus: management VPN and policy]
    C --> S[RelayX: switching and VLAN transport]
    S --> F[Forge: virtual compute]
    S --> A[Arrakis: production shared storage]
    S --> K[Caladan: encrypted storage and backup copies]
    F --> P[CTRL / Phoenix]
    F --> Sec[Argus, Wazuh, LOG, MON and PKI guests]
    F --> R[Range, Sandbox and DMZ guests]
    F -. Shared data and backup dependencies .-> A
    F -. Backup and storage access .-> K
    P -. Cached observations and bounded requests .-> F
    P -. Evidence from shared services .-> Sec
    A -. Staged encrypted recovery copy .-> K
```

This is a logical dependency map, not a wiring diagram or a declaration that every arrow is an unrestricted firewall path. Storage paths and management paths can fail independently. A local VM boot disk reduces a NAS boot dependency; it does not remove the VM's shared-data dependency.

## Evidence and freshness

This edition was assembled on **18 October 2026** from reviewed project records, dated acceptance receipts and published implementation. Historical results remain dated. Fresh hardware reads during this documentation pass did not complete, so the guide does not present a newly verified full physical inventory. The ongoing encryption migration is a separate live operation, not a completed capability.

Use the [evidence register](evidence.md) to distinguish source-backed deployment records, published executable references, historical acceptance, and outstanding acceptance. No raw appliance exports, WAN/VPN addresses, credentials, device serials or personal media are included.
