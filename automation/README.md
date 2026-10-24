# Automation

[Project home](../README.md)

## Inspectable implementation

[Enterprise IOC evidence worker](investigations/README.md): bounded historical searches, deterministic checks, structured evidence receipts, fair scheduling and explicit incomplete results. Includes offline tests.

[Bounded packet evidence reader](packet-evidence/README.md): sanitized reference implementation with synthetic VLAN/PCAP tests; no real captures or credentials.


## Recorded operational automation

The project also operates certificate renewal, source-health collection, guarded update checks, backup verification, media delivery/reclamation and traffic-simulation schedules. Their capabilities and verification scope are documented in the [delivery record](../docs/archive/delivery-record.md). Published components are indexed in the [source catalogue](../docs/showcase/component-index.md); the [recovered traffic controller](../implementations/traffic-simulator-recovered/README.md) now includes actual deployed source. Full deployment inputs remain incomplete.

No code in this repository should be treated as permission to execute against production. Deployment requires the documented host prerequisites, protected configuration and rollback path. GitHub is not a secret store or a production control plane.
