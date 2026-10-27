# RelayX — switching, storage transport and observation

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

## Purpose

RelayX is the MikroTik CRS354 core switch. Its role includes VLAN transport, physical connectivity, storage aggregation, TAP/mirror delivery and its own management security. Cerberus makes routed firewall decisions. A switch-local input rule protects the switch itself; it is not an inter-VLAN access policy.

The platform has 48 one-gigabit access ports, four 10 Gb SFP+ ports and two 40 Gb QSFP+ ports. These are hardware capabilities, not evidence that every port is connected or that every workload can consume that capacity. The project's port labels and observed state are more useful than a theoretical aggregate switching number.

## Implemented forwarding and trust boundaries

| Area | Implemented behavior | What must remain distinct |
|---|---|---|
| Production VLAN bridge | Tagged management CPU admission and ingress filtering; hardware offload retained | Data-plane switching versus access to RouterOS itself |
| Wi-Fi and TAP bridges | Existing membership preserved during recorded hardening | Wi-Fi client access versus passive capture transport |
| Caladan storage | Four-port LACP bond, tagged management VLAN transport, observed member state | Aggregate bandwidth versus single-flow throughput |
| Capture forwarding | TAP input on ether46; mirror destination through sfp-sfpplus1 toward Forge/Argus | The capture port is not Caladan storage |
| Management exposure | Source-restricted SSH, HTTPS and WinBox; explicit management/VPN protection | A permitted service address does not by itself prove a remote client can reach it |
| Discovery | Scoped infrastructure neighbor-discovery list | Discovery is not required on every guest, unused or TAP interface |

The 12 October hardening record documents ten switch-local IPv4 input rules, tagged CPU admission, removal of stale VLAN memberships and disabling an unused reverse-proxy listener. Fresh SSH and CA-verified HTTPS passed. The existing management VPN exception remained present. These checks were not a login test from the operator's Mac.

Management-affecting work used a timed rollback guard. Switching offload and Wi-Fi/TAP membership were preserved. No RouterOS upgrade or switch reboot was performed in that change. RouterOS/firmware updates remain deliberate maintenance, excluded from unattended OS patching.

## Compute-to-storage physical path

Forge `nic5` is dynamically learned on `sfp-sfpplus4` in VLAN 80; 24 October link monitoring confirmed 10 Gb/s full duplex and bridge hardware offload. Arrakis uses its recorded `sfp-sfpplus3` path and Caladan the four-member bond. [Complete physical diagram and evidence](../showcase/architecture.md#2-physical-storage-transport). The local NAS route does not require a Cerberus gateway hop.

## Switch telemetry and the detection path

```mermaid
flowchart LR
    Ports[Links, speeds and error counters] --> Local[RelayX scheduled health script]
    Local --> TLS[CEF over verified TLS]
    TLS --> LOG[LOG source-restricted receiver]
    LOG --> Argus[Security Onion indexing]
    Argus --> Health[CTRL evidence and freshness checks]
    Health --> UI[Phoenix expandable switch and detection health]
```

The native health script runs every five minutes. Its recorded baseline tracks link/speed changes, increments in FCS/overflow/transmit-drop counters, and sustained CPU, memory and flash pressure. Counter state is in memory and rebaselines after reboot. The original monitored-port set predates the later four-member Caladan bond; full per-member scheduler coverage should be rechecked before claiming all four members are covered by that older script. Phoenix's separate LACP view was tested against all four paths.

RelayX's CEF log delivery uses TLS to LOG's restricted receiver; onward delivery uses the enterprise authenticated logging path. Info and warning test messages were indexed once with RelayX attribution. Earlier records of an untrusted management certificate were superseded by the later CA-verified HTTPS acceptance; older screenshots and records must retain their dates.

## Analysis tools and inspectable evidence

| Tool / implementation | Operator question | Evidence status |
|---|---|---|
| RouterOS interface and bond monitors | Is the port negotiated at the expected speed, and is the LACP member active? | Dated native acceptance and [published connection summary](../../evidence/infrastructure-review-2026-10-18.json) |
| Bridge VLAN/port configuration comparison | Did hardening alter actual forwarding membership? | E266 records preserved active forwarding and offload |
| TLS log tests and indexed source search | Did switch events arrive with intact attribution? | E82/E266 dated delivery evidence |
| Five-minute health script | Are link transitions or new hardware/error counters visible? | Deployment receipt reviewed; raw switch configuration stays private |
| Benign detection canary | Does one known flow reach the sensor and index? | [Security pipeline explanation](security.md#detection-path-proof) |
| Recorded switch assessment | Which upgrades are useful and which are deferred? | [RelayX assessment](../../assessments/arrakis-encryption-migration/RELAYX-ASSESSMENT.md) |

## Capacity findings and limits

Historical busy-interval sensor samples showed packet drops, including one roughly 8.65 percent interval. A bounded sample also found repeated identical frames. This establishes a visibility limitation worth investigating; it does not establish whether every duplicate came from mirroring, retransmission or another path. A quiet zero-drop sample cannot certify sustained capture capacity.

The recommended response is to trace mirror sources, physical paths, receive queues and sensor processing before removing visibility or enabling expensive bridge CPU processing. No claim is made that RelayX tuning alone fixes Argus capture loss.

## Recovery and safe change order

Inspect both ends of a storage bond before changing either. Save the native configuration privately, preserve the management path, arm a bounded rollback and verify fresh access after applying. A switch-only rollback against a NAS still configured for LACP can break access. Prefer coordinated rollback of NAS mode and switch membership; do not restore an old full switch export over newer unrelated changes.

Related: [Infrastructure index](README.md) · [Cerberus routing](cerberus.md) · [Storage connections](storage.md#network-paths)
