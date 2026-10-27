# Project DAEMON — Connection reference

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

[![Network architecture with VLAN and connection identities](../diagrams/daemon-network-detail.svg)](../diagrams/daemon-network-detail.svg)

[Full-resolution PNG](../diagrams/daemon-network-detail.png) · [Editable SVG](../diagrams/daemon-network-detail.svg) · [Generator](../diagrams/technical.py) · [Current collection](../../evidence/network-map-20261026.json)

This replaces the unlabelled connection view on the project homepage. It is a dated technical diagram, not a live health display. Physical links, VLAN attachments and logical communications have separate sections so an API arrow cannot be mistaken for another cable. The earlier [October illustration](../screenshots/daemon-public-master.png) remains historical; its counts, placements and encryption statements are not current acceptance evidence.

## How to read the actual connections

| Connection | Identity and transport | What it establishes |
|---|---|---|
| Cerberus to RelayX | Recorded igb1 to ether1 trunk; native router VLANs 10, 20, 30, 40, 50, 60, 70, 80 | Router subinterfaces and switch tag membership agree. Cable identity is from earlier project records; no fresh cable trace or throughput test. |
| Forge-01 to RelayX | nic5 / vmbr0; SFP+4, 10 Gb; host management/storage via vmbr0.80 | Physical forwarding-table correlation on 24 October, refreshed host carrier/speed and switch membership on 26 October. |
| Forge-02 to RelayX | eno1 + eno2 / bond0 / vmbr0; ether41 + ether42, 802.3ad; VLAN 80 | Two active 1 Gb host members, matching two-member switch bond. Additional configured members have no carrier and are not counted as active capacity. |
| Arrakis to RelayX | eno1 / vlan80; SFP+3, 10 Gb | NAS endpoint evidence is dated 24 October; switch membership is refreshed 26 October. The switch admits additional tags on this trunk; that does not mean the NAS has corresponding IP interfaces. |
| Caladan to RelayX | eno1/2/3/4, bond0, VLAN 80; ether35/36/39/40 | Four 1 Gb LACP members in the dated NAS receipt; current switch bond remains 802.3ad. Aggregate capacity is not single-flow speed or an independent redundant switch. |
| Capture to Argus | TAP ether46; recorded mirror output SFP+1; Forge nic1 / vmbr1; Argus capture vNIC | Passive observation transport, separate from Argus management on VLAN 80. Coverage and packet loss require their own evidence. |
| Sandbox | vmbr2 / guest tag 160 on Forge | Virtual attachment, absent from RelayX's physical VLAN table. Kali also has a VLAN 60 interface; virtual links and dual-homing prevent a blanket air-gap claim. |
| Wi-Fi | Separate WIFI-BRIDGE, ether2/ether3 | Wi-Fi is not assumed to be one of the numbered production VLANs. A tunneled client enters policy through its WireGuard interface. |

Enterprise describes a production role spanning management and selected application networks. Range is more than its BSD guests: it includes Windows/AD, application, database, file, Linux, scanner, sensor and exercise systems. The Range controller has a VLAN 80 attachment despite its name. The map does not infer trust from names.

## What communicates over those connections

| Initiator / consumer | Destination | Protocol or dependency | Boundary and evidence limit |
|---|---|---|---|
| Hypervisors | Arrakis / Caladan | NFS and SMB/CIFS storage | Recorded Forge-01 storage routes use VLAN 80 without a gateway. Same-subnet storage bypasses the routed firewall. [Dated route evidence](../../evidence/2026-10-24-topology/storage-routes.json). |
| Operator | Phoenix / management services | WireGuard access, HTTPS frontends, scoped SSH | Management VPN and provider VPN have different purposes. [Protected path implementation](../infrastructure/cerberus.md). |
| Seerr | Radarr / Sonarr | Request and approval APIs | Same service environment; application authentication remains required. |
| Radarr / Sonarr | Prowlarr and download service | Indexer integration and downloader APIs | VLAN 20 to VLAN 70 is routed; this diagram is not a new firewall permission grant. |
| Downloader | External acquisition services | Provider-routed transfer, TLS Usenet where configured | Acquisition hold is separate from general Internet fallback. [Provider gates](../../automation/proton-activation/README.md). |
| Acquisition / importer / Plex | Staging and NAS media | Filesystem, virtiofs, SMB; import followed by indexing | API success, file copy, indexing and playback are separate acceptance steps. [Media architecture](architecture.md#7-media-is-a-dependency-pipeline-not-one-vm). |
| Enterprise hosts and appliances | LOG then Argus | Authenticated logging paths | [Logging implementation](../infrastructure/security.md). TLS labels apply to enrolled paths, not every protocol. |
| Enterprise endpoint agents | Wazuh / Elastic Fleet | Inventory and host-event ingestion | Enrollment, online status and recent searchable events are independently checked. Agentless appliances are not drawn as Fleet agents. |
| Network observation | Argus | Mirrored/TAP frames, Suricata and Zeek processing | Passive coverage is not proof that all east-west traffic is observed. [Capture limits](../infrastructure/relayx.md). |
| MON and collectors | Phoenix | Metrics and source-attributed API evidence | Cached status must carry freshness and errors; the diagram is not evidence of current green status. |
| Service certificate clients | Issuing CA | Certificate issuance/renewal | CA trust and encryption at rest do not imply end-to-end encryption for NFS, local IPC or all application APIs. |

Exact application listeners and current firewall rule order are not asserted by this collection. Protocol names explain the dependency; do not build new allow rules from this table. The public view deliberately omits addresses, private DNS, account identities and provider endpoints.

## Evidence, reproduction and change controls

The 26 October collection read allowlisted fields from RelayX bridge VLAN/port/bond tables, both Proxmox hosts' kernel interfaces and guest network assignments, and Cerberus native interface/VLAN configuration. It did not collect VM notes, addresses, authentication material, packet payloads or full appliance exports. It did not change routing, bonds, firewall rules, services or guests. Earlier NAS and storage observations retain their dates.

To regenerate the SVG using Python's standard library:

```sh
python3 docs/diagrams/technical.py
```

The generated SVG is the source of the PNG rendition. Review all text and final pixels before publishing; a regenerated figure must not silently convert dated evidence into a current verification claim. Refresh the evidence and reviewed labels together. The prior image remains available for rollback through Git; no history rewrite is needed.

## Publication questions this view now answers

- Which lines are physical, and which are service dependencies?
- Which switch ports, NICs, bonds and VLANs are involved?
- Which traffic is switched locally, routed, observed passively, or transported inside a VPN?
- Where do workloads live, and where is their persistent data?
- What does LACP add, and what does it not add?
- Are exercise networks actually separated, including dual-homed guests?
- Where can the reader inspect implementation evidence rather than trust a diagram?

Remaining public-write-up gaps are stated rather than filled with invented numbers: current firewall reachability acceptance, all VLAN role assignments, precise per-service listeners, end-to-end throughput, power draw/cost/noise, failure-domain testing, and independent recovery evidence. Current backups are not proof of a completed disaster-recovery test. Full unattended-operation acceptance remains in progress.

## What peer feedback changed

We reviewed accessible discussions of Claude/ChatGPT-assisted homelab maps rather than substituting invented comments for the unavailable original thread. These are reader observations, not independent security audits or proof that a suggested product is appropriate here.

| Actual reader concern | Project DAEMON response | Status |
|---|---|---|
| VLAN labels disappeared during sanitization, creating the impression of a flat network; readers also found the layout too busy. [ChatGPT-assisted map discussion](https://www.reddit.com/r/homelab/comments/1un134s/looking_for_feedback_on_my_homelabnetwork_diagram/) | Keep VLAN IDs and roles, strip addresses/secrets, separate physical transport from membership and service dependencies. | Addressed in the redraw. |
| Missing UPS/backup targets and DNS dependency on a failed host drew questions in the same discussion. | Show shared failure domains and the recorded absence of a UPS; document local recovery versus off-site protection and the DNS dependency below. | Disclosure improved; missing resilience is not represented as implemented. |
| Readers asked how a Claude-built interactive diagram is updated, and the author clarified that some depicted redundancy was still planned. [Interactive diagram](https://www.reddit.com/r/homelab/comments/1x28wt5/interactive_diagram/) | Explicitly label this map a dated snapshot. Separate configured attachments, observed links, historical receipts and untested capability. | Addressed; no live status or simulated-failover claim. |
| An automated Claude-assisted map prompted requests for source, questions about AP cabling, and questions about workload isolation. [Automated homelab map](https://www.reddit.com/r/selfhosted/comments/1wq3tkj/got_tired_of_manually_updating_my_homelab_map_so/) | Publish the deterministic SVG generator; explain physical versus virtual paths, guest roles, VLAN boundaries and unverified AP/uplink detail. | Source provided; complete AP port tracing and unattended public-map refresh remain unverified. |
| Readers favored separating physical and logical information instead of cramming everything into one canvas. [Homelab diagrams discussion](https://www.reddit.com/r/homelab/comments/1x15dox/homelab_diagrams/) | Numbered transport, membership, protocol and evidence sections; deeper implementation is linked rather than embedded as tiny text. | Addressed in layout. |

### DNS, recovery and dependency answers

Cerberus supplies the documented internal DNS role. Client name resolution depends on that service and on the DNS settings of the actual Wi-Fi or WireGuard path; a working IP connection does not prove DNS or certificate trust. The map does not claim a tested independent secondary resolver. Range AD DNS is a separate exercise dependency, not the production resolver. Exact client DNS assignment and fallback acceptance require a fresh client-path check.

Arrakis supplies production shared-storage roles; Caladan supplies recovery/baseline and data roles. Backup data and working VM disks are different dependencies. Local copies do not protect against loss of the entire site. Two compute nodes and LACP do not establish automatic workload failover, redundant routing, redundant switching or independent power. The recorded environment has no UPS; that is an acknowledged limitation, not a missing icon for an installed device. See [storage implementation](../infrastructure/storage.md) and [workload backup policy](../../implementations/workload-backup-retention/README.md) for dated evidence.

### How this map stays accurate

This figure was produced with AI-assisted engineering: code generated an SVG, allowlisted native observations supported its labels, and the rendered pixels were inspected. The public graphic does not run model inference, discover devices, monitor availability or simulate failures. The generator is deterministic but its reviewed labels are still manually maintained; rerunning it alone does not refresh the inventory.

For each significant network change: collect both ends of the affected connection; reconcile ports, VLANs, bonds, guest placement and downstream consumers; update evidence dates and labels together; regenerate SVG/PNG; inspect layout and sanitization; run documentation and reproduction checks; review the exact Git diff; publish through the established PR workflow. Preserve unknown state when collection fails. Automated collection-to-map drift detection is a remaining improvement, not a deployed claim. Automated publication must retain the outbound sanitization boundary.

### Remaining gaps worth addressing before a detailed showcase

- Physical Wi-Fi AP identities, cable endpoints and negotiated rates have not been freshly traced end-to-end.
- A directional firewall reachability matrix, including management, exercise access and acquisition fallback, needs fresh rule/alias/state and client-path acceptance evidence.
- Roles for configured VLANs 10/30/40/50 and VLAN 88 need reconciliation rather than guessed labels.
- Single-switch/router/site dependencies remain; power protection, measured power/noise/cost and recovery time objectives are not established by the drawing.
- Complete workload placement and listeners should be refreshed from inventory for the detailed implementation view. Configured vNICs do not prove services are running.

No production changes were made to answer these comments. Correcting a diagram cannot close an operational gap; this review makes the distinction visible.
