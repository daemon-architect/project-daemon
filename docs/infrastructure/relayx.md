# RelayX — switching, storage transport and observation

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)


## November 4 staged RouterOS activation

[Actual source, exact native activation/verification commands, dependency and trust handling, tests and receipt](../../implementations/maintenance/vendor-activation/README.md). The explicitly approved restart activated the already-downloaded RouterOS 7.25.1 package, previously 7.24.2. All three bridges, fifty-two ports, nine VLAN rows, one bond/eight logging rules retain configured intent; all fourteen previously running physical links returned. The weak-exponent RSA host key rotated as documented; one matching local pin was updated only after corroboration, with strict checking/unrelated entries retained. Controller root had no matching pin. Independent receiver corroboration is not misrepresented as mutual TLS identity proof. Protected management/LOG/Phoenix sources passed; the operator's Mac end-to-end path was not directly tested. RouterBOOT remains 7.24.2 with 7.25.1 offered; no flash or second reboot occurred. Updater privilege and manual appliance policy remain unchanged.

## Port and consumer index

| Port / bundle | Connected responsibility | Next page |
|---|---|---|
| ether1 | Cerberus VLAN trunk, recorded igb1 mapping | [Cerberus](cerberus.md) |
| SFP+4 | Forge-01 production/storage uplink, 10 Gb | [Forge-01](forge-01.md) |
| ether41 / ether42, bond-forge02 | Forge-02 two active 1 Gb LACP members; management VLAN 80 | [Forge-02](forge-02.md) |
| SFP+3 | Arrakis recorded storage path, 10 Gb | [Arrakis](arrakis.md) |
| ether35 / 36 / 39 / 40, bond-caladan | Caladan four-member LACP, tagged VLAN 80 | [Caladan](caladan.md) |
| ether46 and SFP+1 | TAP input and capture output toward Forge/Argus | [Security capture path](security.md#argus--security-onion) |
| ether2 / ether3 | Separate Wi-Fi bridge | [Connection scope and missing AP evidence](connections.md#evidence-still-required) |

The [connection register](connections.md) records provenance and consumers. A port label, configured member, physical carrier, distributing member and end-to-end application success establish different facts.

## Configuration decisions and script provenance

Switch-local input policy protects RouterOS's own management services; inter-VLAN forwarding policy remains Cerberus's responsibility. The bridge CPU admits tagged management traffic while recorded Wi-Fi/TAP membership and hardware offload are preserved. LACP provides member resilience and aggregate capacity; it does not increase one ordinary flow to the sum of all members. [Decision record](../decisions/README.md#switching-and-link-aggregation).

The five-minute health routine reports link/speed changes and increasing error counters through attributed TLS logging. The [current native body, deployment tool, collector template, units, tests and receipts](../../implementations/relayx-health/README.md) are published together; the original extraction remains historical. Clean bootstrap acceptance is still separate. The [automation walkthrough](../reference/automation.md#relayx-native-health-and-hardening) and [standalone deployment/rollback inputs](../../implementations/relayx-health/README.md) explain the current native body, controller parser and remaining clean-bootstrap limits. [Dated security review](../../assessments/relayx/security-review-20261018.md) is a historical version/exposure assessment, not a current patch certificate.

Read-only RouterOS terminal checks:

```text
/interface bonding print detail
/interface bonding monitor [find where name="bond-caladan"] once
/interface bonding monitor [find where name="bond-forge02"] once
/interface bridge vlan print detail
/interface bridge port print detail
/ip firewall filter print detail
```

Inspect actual interface names and current output through authorized access. These commands read state; they do not apply the historical hardening script or upgrade firmware. Review both bond ends and fresh management access before a change. [Operating and rollback constraints](#recovery-and-safe-change-order).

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

The inline native health scheduler runs every five minutes; [current source and dated acceptance](../../implementations/relayx-health/README.md) are now published. Its recorded baseline tracks link/speed changes, increments in FCS/overflow/transmit-drop counters, and sustained CPU, memory and flash pressure. Counter state is in memory and rebaselines after reboot. The original nine-port list is historical. The [deployed v2 observer](../../implementations/relayx-health/README.md) now discovers configured Ethernet bond members and reports fourteen ports, covering all four Caladan and both Forge-02 members; automatic execution, indexing and the actual Phoenix detail passed. Phoenix's separate LACP view was tested against all four paths.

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
