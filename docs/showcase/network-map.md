# Project DAEMON

Network & Infrastructure

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

[![Project DAEMON — Network & Infrastructure](../diagrams/daemon-network-architecture.svg)](../diagrams/daemon-network-architecture.svg)

**[Download PNG](../diagrams/daemon-network-architecture.png) · [Connection diagram](../diagrams/daemon-network-detail.svg) · [What runs here](network-capabilities.md)**

Cerberus routes traffic and provides DNS, DHCP and VPN access. RelayX connects the servers, storage and client networks. Forge runs the virtual machines; Arrakis and Caladan provide shared storage and recovery copies. Phoenix brings monitoring, investigations and supported operations into one interface.

The Range contains Windows, Active Directory, Linux, application servers and security tools. Sandbox holds practice targets such as Juice Shop and Metasploitable. Media services run separately from those exercise networks.

## Connections

[![Project DAEMON — connection detail](../diagrams/daemon-network-detail.svg)](../diagrams/daemon-network-detail.svg)

**[Download detailed PNG](../diagrams/daemon-network-detail.png) · [Ports, protocols and sources](network-map-reference.md)**

This view includes NICs, switch ports, bonds, bridges, VLAN membership, storage protocols and logging paths. Same-subnet storage traffic switches through RelayX without a Cerberus hop. LACP combines capacity across flows; it does not give a single transfer the combined speed of every member.

## Dates and source

Switch, router and hypervisor checks: **26 October 2026**. NAS connections and storage routes: **24 October 2026**. These are configuration diagrams, not live status displays. No new failover or throughput tests were performed for this redraw.

The [source and verification notes](network-map-reference.md#evidence-reproduction-and-change-controls) explain what was checked. The [peer-review notes](network-map-reference.md#what-peer-feedback-changed) record the Reddit feedback used to improve the diagrams and the remaining gaps.

Generate the diagrams from their published Python source:

```sh
python3 docs/diagrams/redraw.py
python3 docs/diagrams/technical.py
```

AI assisted the code and documentation. Labels were checked against system records and the rendered images were inspected. The scripts redraw the diagrams; they do not discover changes or publish automatically. Addresses and secrets are excluded.
