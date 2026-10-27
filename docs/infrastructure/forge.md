# Forge — compute and recovery

> **October 27 operating checkpoint:** Forge-02 management has not returned after the scheduled restart. Its current boot stage cannot be verified remotely, and the operator is away without physical access. Both links are physically up, with one switch-selected fallback member and a defaulted LACP partner; the cause remains unverified. Forge-01 was not rebooted and remains quorate with the Arrakis witness. Further installation work is held. [Observed outcome and guarded schedule recovery](../../assessments/full-infrastructure-restart/2026-10-27/README.md#actual-outcome-and-recovery--october-27).

The current link failure is more specific than physical carrier: the LACP peer is defaulted and neither alternative management path recovered the host. [Remote diagnosis, original-state restoration and exact remaining limits](../../assessments/full-infrastructure-restart/2026-10-27/README.md#missing-lacp-negotiation-bounded-remote-diagnosis).

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)


## Choose a host or workflow

| Need | Direct guide |
|---|---|
| Forge-01 hardware, workload placement and physical paths | [Forge-01](forge-01.md) |
| Forge-02 R430, RAID/LVM, active members and enrollment | [Forge-02](forge-02.md) |
| Cluster voting and witness dependencies | [Cluster procedure](../runbooks/forge-cluster-quorum.md) |
| Backup pruning and exact deletion guards | [Automation walkthrough](../reference/automation.md#workload-backup-pruning) |
| Host updates, observer, certificates and configuration backup | [Automation walkthrough](../reference/automation.md#hypervisor-and-enrollment-automation) |
| Every guest's recorded resources and OS evidence | [Rebuild inventory](../../implementations/proxmox/rebuild-inventory/README.md) |
| Why the design uses local boot and separate witness | [Compute decisions](../decisions/README.md#compute-and-quorum) |

## Purpose and services

Forge-01 and Forge-02 are the Proxmox members of the DAEMON cluster. Forge-01 hosts the established enterprise and exercise workloads; guest placement must be read per node. It provides virtual CPU, memory, disks and network interfaces; guest lifecycle operations; backup creation; and temporary isolated restores. Phoenix exposes selected observations and guarded operations, while Proxmox remains the execution authority.

For Forge-01, the recorded hardware inventory identifies **two Intel Xeon E5-2690 v4 CPUs: 28 physical cores and 56 threads total**. That is an inventory observation, not a current free-capacity measurement. A newly acquired GTX 1660 SUPER is a proposed Plex accelerator; installation and passthrough have not been verified. Memory, available slots, GPU power and riser compatibility must be checked before a hardware change.

| Workload group | Functional purpose | Important dependency |
|---|---|---|
| CTRL / Phoenix | Operator interface, collectors, evidence and bounded action workflows | Hypervisor access, source systems, local state and authentication |
| Argus, Wazuh, LOG and MON | Network/host evidence, log transport, metrics and alerting | Capture path, source delivery, indexing and retention |
| Issuing CA and offline Root CA | Service identities and certificate issuance | Protected signing material; deliberate root-CA lifecycle |
| Operations and Git guests | Administrative execution and curated publication | Pinned management access and protected local credentials |
| Plex and supporting services | Playback, requests, cataloguing and acquisition | Shared media, staging, service APIs and acquisition network policy |
| Range/Sandbox/DMZ | Training workloads and isolated service scenarios | Environment-specific network policy and known baselines |

This table describes roles, not a claim that every listed guest is powered on. Environment membership, installed service, boot policy and current power state are distinct fields.

## Implementation decisions

**Local infrastructure boot disks.** Record E170 documents local boot placement for seven then-running enterprise guests: Argus, Issuing CA, LOG, MON, CTRL, Wazuh and daemon-ops. The operations VM's boot and cloud-init devices were relocated without a guest reboot. Active QEMU block devices, configuration invariants and management reachability were checked. This reduces dependence on Arrakis during NAS maintenance. It does not establish that every guest disk or application dataset is local.

**Bounded execution.** The web interface submits constrained requests; workers execute permitted operations and retain receipts. The operations queue uses locking and atomic publication to prevent duplicate submissions and partially written jobs. Browser access does not imply arbitrary root-shell authority.

**Purpose-based startup.** The intended boot policy starts necessary enterprise services, rather than automatically starting every exercise machine. Startup policy must be inspected alongside shared storage and service dependencies; a powered-on VM is not proof its application is ready.

## Physical storage attachment

[![Forge physical storage uplink](../diagrams/storage-paths.svg)](../diagrams/storage-paths.svg)

Current 24 October kernel and switch evidence maps `vmbr0.80` through `vmbr0` and `nic5` to RelayX `sfp-sfpplus4`. Both physical ends negotiated 10 Gb/s; the switch reports full duplex and hardware offload. All inspected NFS/CIFS stores route through this VLAN 80 interface without a gateway. The separate `nic1/vmbr1` path is not this storage route. [Detailed evidence and protocols](../showcase/architecture.md#2-physical-storage-transport).

## Backup versus tested recovery

The recorded MON restore used a temporary VM with all virtual NICs removed before boot, onboot disabled, limited resources and rate-limited input. Local checks verified the root filesystem, Grafana, Prometheus and Alertmanager, followed by ownership-checked cleanup. A separate LOG test established restore and OS boot from Caladan storage. Neither is a test of all guests or whole-site failover.

The recurring MON eligibility scheduler checks daily; a restore becomes due after thirty days without a successful test. It defers for occupied temporary IDs, unresolved cleanup, active tasks, insufficient headroom or unavailable production MON. These checks are conservative gates, not a cluster-wide maintenance lock.

## Implementation and analysis tools

| Tool / source | Used for | Evidence |
|---|---|---|
| Proxmox `pvesh`, `qm`, task status and guest agent | Guest configuration, disk placement, lifecycle and local validation | [Published recovery evidence](../../evidence/recovery-and-media-20261015.json) |
| Isolated controller restore worker | Test recovery prerequisites without attaching the copy to production networks | [Worker](../../assessments/arrakis-encryption-migration/controller_restore_worker.py) · [Receipt](../../assessments/arrakis-encryption-migration/controller-restore-verification.json) |
| Migration cutover preflight | Trace mounts, storage consumers and conditions before disruption | [Preflight](../../assessments/arrakis-encryption-migration/CUTOVER-PREFLIGHT.md) · [Dependency receipt](../../assessments/arrakis-encryption-migration/forge-dependencies.json) |
| `daemon-restore-schedule` | Eligibility and bounded recurring MON restore execution | Deployment records E249/E251; source remains inside the lab |

## Operating checks and recovery limits

Before a NAS outage, identify active guest disks, external mounts, backup tasks and application writers. Before a Forge shutdown, stop dependent guests while storage and logging remain available. Do not assume a retained old disk is a current rollback target after the new disk has accepted writes.

Forge-02 is a Dell R430 and is already joined to Forge-01. QUORUM-01 runs on Arrakis and provides the third vote. Automatic guest failover is not enabled. The witness shares site power and network dependencies, and quorum does not replace shared-storage availability. [Cluster configuration, commands and acceptance](../runbooks/forge-cluster-quorum.md).

The initial cluster receipt described an empty Forge-02. A later running guest is recorded in the [runtime-check outcome](../../assessments/full-infrastructure-restart/README.md); do not use the empty-host assumption for maintenance. The [26 October connection reference](../showcase/network-map-reference.md) identifies Forge-02's two active 1 Gb LACP members.

Related: [Infrastructure index](README.md) · [Storage dependencies](storage.md) · [Operating schedule](operations.md)
