# Systems

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)


Follow the names on the network map to their operating guides.

| System | Role | Guide |
|---|---|---|
| Cerberus | OPNsense routing, firewall, DNS, DHCP and WireGuard | [Network policy and VPNs](cerberus.md) |
| RelayX | VLAN switching, server uplinks, LACP and capture transport | [Ports and switching](relayx.md) |
| Forge-01 / Forge-02 | Proxmox compute; two-node DAEMON cluster | [Compute and recovery](forge.md) |
| Arrakis | Production shared storage and QUORUM-01 witness hosting | [Storage](storage.md#arrakis), [witness placement](../runbooks/forge-cluster-quorum.md) |
| Caladan | Shared data, backup copies and exercise baselines | [Storage and recovery](storage.md#caladan) |
| CTRL / Phoenix | Operator interface, collectors and scoped action workers | [Phoenix](phoenix.md) |
| Argus / Security Onion | Network detection, search and Enterprise Fleet | [Security monitoring](security.md#argus--security-onion) |
| Enterprise Wazuh | Host events, package inventory and configuration assessment | [Wazuh](security.md#enterprise-wazuh) |
| LOG / MON / PKI | Log transport, metrics, alerts and certificates | [Shared services](security.md#shared-enterprise-services) |
| Range / Sandbox guests | Exercises, application targets and lab monitoring | [Full Range guide](../showcase/range.md) |
| Media guests | Requests, acquisition, import and playback | [Media services](../showcase/network-capabilities.md#media) |

## Operation

[Schedules and recovery](operations.md) · [Updates](system-updates.md) · [Inventory](../inventory/README.md) · [Runbooks](../runbooks/README.md)

The Arrakis encryption migration and original retirement are complete. The cluster has two compute members and an Arrakis-hosted witness; automatic guest failover is not enabled. Storage access, quorum and guest readiness have separate dependencies. Read the dated acceptance in each guide before using it as an operating procedure.
