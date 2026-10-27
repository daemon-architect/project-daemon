# Systems

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)


Follow each map name to its handbook: platform, connections, consumers, configuration, scripts, decisions, routine checks, recovery and evidence. [All connections](connections.md) · [How automation works](../reference/automation.md) · [Engineering decisions](../decisions/README.md).

| System | Role | Guide |
|---|---|---|
| Cerberus | OPNsense routing, firewall, DNS, DHCP and WireGuard | [Network policy and VPNs](cerberus.md) |
| RelayX | VLAN switching, server uplinks, LACP and capture transport | [Ports and switching](relayx.md) |
| Forge-01 | R630 established compute, local infrastructure boot and capture path | [Forge-01 handbook](forge-01.md), [shared compute procedures](forge.md) |
| Forge-02 | R430 second compute member, LACP and Enterprise enrollment | [Forge-02 handbook](forge-02.md), [shared compute procedures](forge.md) |
| Arrakis | Production shared storage and QUORUM-01 witness hosting | [Arrakis handbook](arrakis.md), [witness placement](../runbooks/forge-cluster-quorum.md) |
| Caladan | Shared data, backup copies and exercise baselines | [Caladan handbook](caladan.md) |
| CTRL / Phoenix | Operator interface, collectors and scoped action workers | [Phoenix](phoenix.md) |
| Argus / Security Onion | Network detection, search and Enterprise Fleet | [Argus handbook](argus.md), [shared pipeline](security.md) |
| Enterprise Wazuh | Host events, package inventory and configuration assessment | [Wazuh handbook](wazuh.md) |
| LOG | Source-attributed encrypted log transport | [LOG handbook](log.md) |
| MON | Metrics, dashboards and local notifications | [MON handbook](mon.md) |
| PKI | Root/issuer lifecycle and service certificate consumers | [PKI handbook](pki.md) |
| Git workspace | Curated source, evidence and authorized GitHub publication | [Git handbook](git.md) |
| Range / Sandbox guests | Exercises, application targets and lab monitoring | [Full Range guide](../showcase/range.md) |
| Media guests | Requests, acquisition, import and playback | [Media handbook](media.md) |

## Operation

[Schedules and recovery](operations.md) · [Updates](system-updates.md) · [Inventory](../inventory/README.md) · [Runbooks](../runbooks/README.md)

The Arrakis encryption migration and original retirement are complete. The cluster has two compute members and an Arrakis-hosted witness; automatic guest failover is not enabled. Storage access, quorum and guest readiness have separate dependencies. Read the dated acceptance in each guide before using it as an operating procedure.
