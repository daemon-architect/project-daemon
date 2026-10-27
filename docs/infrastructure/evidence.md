# Evidence register and documentation boundaries

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

> **Status reconciled 22 October 2026:** Evidence now includes completed migration/retirement, controller promotion, update acceptance, audit delivery and Phoenix R62. Follow the current index rather than treating the original evidence dates below as the latest review. [Current delivery status](../CURRENT-STATUS.md).

This guide reconciles implementation records with targeted receipts and existing reviewed source. It does not republish raw project notes or certify present health from old screenshots.

| Capability | Source of the claim | Evidence classification | Limitation |
|---|---|---|---|
| Forge CPU topology | Recorded Plex compute assessment | Historical hardware inventory | Not a fresh capacity or slot/power assessment |
| Local enterprise boot disks | E170 operations/storage record | Recorded live relocation and runtime acceptance | Shared-data dependencies remain |
| Arrakis pool and upgrade | E83/E150; 18 October readiness and pool review | Historical topology/upgrade plus dated readiness receipt | Scrub completion and migration cutover are not claimed |
| Caladan encrypted provisioning | E174/E178, native provisioning receipts | Recorded pool/dataset creation and later sharing/restore acceptance | Capacity and quotas are not current free space |
| Four-member Caladan LACP | 15 October record, member negotiation and UI acceptance receipts | Historical native and browser acceptance | No cable-pull test or sustained aggregate throughput certification |
| RelayX hardening | E82/E84/E266 and targeted hardening receipt | Recorded control-plane checks and delivery tests | Initial certificate/discovery records were superseded by later acceptance |
| Switch and canary monitoring | Native scheduler receipt, offline signature checks and live indexed canary record | Historical deployment and sampled end-to-end proof | Only a defined path; peak-load capture loss remains a concern |
| Enterprise TLS logging | E67 plus delivery and negative-path receipts | Historical source-delivery tests | Test messages do not establish completeness of all logs |
| Isolated restore | E178/E249/E251 and published restore evidence | Historical LOG/MON acceptance and MON scheduler policy | No automatic whole-environment failover |
| Security assurance | Published 18 October implementation, tests and screenshots | Deployed behavior with explicit pending work | Findings and upgrade validation gaps remain |
| Provider VPN activation | Published live follow-up and isolated recovery tests | Historical live switch acceptance plus fixture tests | Reboot/live-outage recovery is not fully accepted |
| Encryption migration | Published guard, verifier, rehearsal and status artifacts | Active staged work | Recovery copy completion is not production encryption completion |

## What this pass verified

- Read the relevant infrastructure records and inspected selected native acceptance receipts.
- Reconciled the older Caladan active-backup/10 Gb descriptions with the later four-member LACP record.
- Distinguished the earlier switch certificate limitation from later verified management HTTPS.
- Compared the canary's offline test receipt with the later activation/live-delivery record; offline validation alone did not send test traffic.
- Kept the recorded busy-interval capture-loss finding visible.
- Identified that the original switch-health port set predates the later storage bond; this needs operational reconciliation rather than an invented claim of complete coverage.
- Linked directly to already-published source, tests and receipts where available. Private-only source is labeled as such.

Fresh Forge and Arrakis hardware reads did not complete during this documentation pass. That is an inspection limitation, not proof those systems failed. No production configuration, service, guest power state or migration setting was changed to obtain documentation.

## Status vocabulary

**Recorded deployment:** an implementation record describes the change. **Historical acceptance:** a dated test established a bounded result. **Published source:** readers can inspect the implementation reference in this repository. **Active work:** an operation or acceptance gate is unfinished. **Proposed:** a design or acquired component has not been verified in service.

The original private records remain inside the lab. Public-facing evidence omits WAN/VPN addresses, credentials, keys, serials, raw traffic and personal media. Existing screenshots are reused with their original capture dates; no new screenshot or benchmark is fabricated for this edition.

Related: [Infrastructure index](README.md) · [Machine-readable review](../../evidence/infrastructure-review-2026-10-18.json)
