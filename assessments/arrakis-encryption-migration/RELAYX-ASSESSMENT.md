# RelayX capability assessment — 2026-10-18

Read-only assessment during the Arrakis encrypted recovery copy. No switch configuration was changed.

## Verified current state

- CRS354-48P-4S+2Q+, RouterOS 7.24.2 stable; Marvell 98DX3257 primary switching chip.
- VLAN-BRIDGE uses VLAN filtering and hardware-offloaded ports. Caladan bond-caladan is hardware-offloaded, four 1 Gb/s members, 802.3ad, layer-3-and-4 hash, one-second LACP.
- Real independent replication streams achieved approximately 2.67–2.72 Gb/s aggregate NAS ingress in two 40-second samples. All four members carried traffic in the second sample; distribution was uneven.
- WIFI-BRIDGE and TAP-BRIDGE ports report hardware offload false. Wi-Fi has DHCP snooping enabled; the main VLAN bridge does not. All three bridges use RSTP. IGMP snooping is disabled.
- Sample switch CPU load was 44%; one observation is not a sustained baseline. SNMP is disabled, while existing SSH-based monitoring remains present. Neighbor discovery is scoped to CRS-DISCOVERY. Plain HTTP, Telnet, FTP and API services are disabled.
- Ethernet counters contain historical transmit drops, particularly on sfp-sfpplus1. A follow-up read found no increasing error/drop counters. Lifetime counters alone do not establish an active fault, and mirror/port role needs complete tracing before remediation.
- BPDU guard is not enabled on the inspected bridge ports. Ports include trunks, hosts and virtual infrastructure; blanket enabling would risk outages.

## Recommended next work, not implemented

1. Trace Wi-Fi and TAP forwarding dependencies and evaluate one hardware-offloaded VLAN-aware bridge with separate isolated VLANs, preserving capture semantics and the Wi-Fi/WG1 management path. MikroTik documents one hardware bridge for this switch family. Plan recovery access, exact VLAN membership and rollback before changing bridges. This is the highest-value architecture review.
2. Extend Phoenix/Grafana visibility with per-port utilization, error/drop rates, LACP member state, hardware-offload status, CPU and PoE power/temperature where supported. Evaluate restricted SNMPv3 authPriv against the existing SSH collector; disabled SNMP is not itself a coverage failure.
3. Review edge-port protections: BPDU guard only on verified endpoint ports, correctly scoped DHCP trust and rogue-server protection, and measured broadcast/unknown-unicast storm thresholds. Validate virtualization and trunks before enabling.
4. Audit traffic-mirroring paths and capture loss end to end. Establish whether the historical sfp-sfpplus1 drops are related to an oversubscribed monitoring destination; do not equate mirror loss with production packet loss.
5. Keep Cerberus as the routed security boundary. Enabling switch L3 offload would require a deliberate policy redesign and could bypass firewall inspection; it is not an automatic throughput improvement for this design.
6. Consider IGMP snooping only if measured multicast distribution warrants it, with a functioning querier. Internet IPTV streams do not by themselves prove a multicast requirement. Jumbo frames also require verified end-to-end support and are not a blanket fix.

Primary references:
- https://help.mikrotik.com/docs/spaces/ROS/pages/30474317/Marvell%2BPrestera%2Bswitch%2Bchip%2Bfeatures
- https://help.mikrotik.com/docs/spaces/ROS/pages/62390319/L3%2BHardware%2BOffloading
- https://manual.mikrotik.com/docs/bridging-and-switching/

No claim that every security setting or switch feature has been audited. Protection, throughput and operational simplicity take precedence over enabling every feature.

## Operator decision — deferred until migration acceptance

On 2026-10-18, the operator requested documentation only and deferred the RelayX improvements until the current Arrakis encryption migration is complete. Do not begin Wi-Fi/TAP bridge consolidation during the recovery copy, verification or cutover.

Revisit after replication completes, snapshot/content/ACL/encryption coverage and recovery checks pass, and the controlled Arrakis encrypted cutover has passed service acceptance. Completion of a replication job alone does not satisfy this gate. Review the proposal with the operator before scheduling the switch change.

Before any bridge migration:
- Trace physical ports, VLAN membership, DHCP/DNS, routing, TAP/mirror paths and the Wi-Fi → WireGuard → management dependency chain.
- Verify independent recovery access and prepare a timed automatic rollback with an explicit cancellation/acceptance check.
- Preserve the storage bond and production VLAN paths; verify affected systems and performance before and after the change.
- Define acceptance checks for Wi-Fi connectivity, Internet/DNS, WG1 management, storage/VM traffic and security capture visibility.
- Plan for an interruption. A brief Wi-Fi-only outage is the intended scope, not a guarantee; a configuration mistake can prolong loss of access or affect other traffic.

Status: DEFERRED by operator. No switch configuration changed for this proposal. Existing replication and monitoring continue independently.
