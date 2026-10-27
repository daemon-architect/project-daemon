# Engineering case studies

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

## From alert counts to evidence-backed investigation

**Problem.** A dashboard count does not explain who communicated, what was resolved, which detector fired, or whether apparently separate observations describe the same event.

**Approach.** Normalize selected fields into a bounded case model; group by source, destination and time window; attach context only through defined matching rules. Extend selected cases with scheduled historical queries. Preserve source document references and distinguish exact-flow association from weaker host/time context.

**Analysis discipline.** Treat duplicate forwarding as a potential confounder. Keep severity separate from confidence. Report missing data and truncation. An empty search is an inconclusive result, not an absence-of-threat claim.

**Result.** Phoenix offers on-demand case timelines and scheduled evidence results. The latest included browser receipt verifies authenticated detail access, anonymous denial, visible evidence receipts and three viewport widths. The worker's query/conclusion tests run locally without lab access.

**Inspect:** [worker](../../automation/investigations/worker.py), [tests](../../tests/investigations/test_worker.py), [browser receipt](../../evidence/phoenix-ioc-browser-2026-10-15.json).

**Remaining work.** Historical Wazuh collection, stronger playbook-specific conclusions and wider coverage. No automatic compromise verdict or containment is claimed.

## Reclaim storage without trusting a misleading checkpoint

**Problem.** Imported media continued consuming staging space. One 45-file job repeatedly stalled because destination ctime changed after filesystem metadata normalization.

**Hypothesis and evidence.** Most copied-file identities differed only in ctime. Recopying on every mismatch caused the worker to use its batch budget on already delivered files. The identity mismatch was real but did not necessarily imply different content.

**Intervention.** Reuse fast-path identities when unchanged. On metadata drift, hash the destination and check identity stability around verification. Save copy progress per batch. Reject content mutations and symlinks; preserve files when the budget expires.

**Measured result.** The recorded job completed all 45 files and reclaimed 23,466,908,023 bytes of staging. Library copies remained. Eight focused tests covered reuse, mutation, budget and checkpoint cases.

**Scope.** This is a documented operational result, not a repository-contained reproduction: the full media module and receipt are still awaiting curated publication. It does not establish that every outstanding import was verified.

## Separate dashboard authority from operation execution

**Problem.** A useful administration dashboard needs privileged capabilities, but the HTTP service should not be able to rewrite application code, forge operation results or accept local broker requests based only on loopback origin.

**Intervention.** Use a dedicated web identity, constrained writable paths, separate request/result ownership, independent workers and distinct broker credentials. Validate target identities and request shapes at the execution boundary.

**Recorded acceptance.** Positive browser/broker paths and negative authorization cases were checked. Anonymous and wrong-service broker calls were rejected. Read-only target lookup and console handshake were verified without guest keyboard input.

**Threat-model limit.** An authenticated or compromised authorized web process still has its permitted broker authority. This is reduced and auditable privilege, not a guarantee against compromise or a completed multi-tenant RBAC design.

## Test the recovery path in isolation

**Problem.** Backup completion says little about whether a guest boots or its services start. Booting a copy on production networking can create duplicate identities and side effects.

**Intervention.** Restore a selected backup into a temporary, ownership-tracked VM; remove NICs; keep automatic startup disabled; boot and inspect local services; clean up only test-owned resources. Bound I/O and guest resources during the test.

**Recorded result.** MON's restored copy had a readable root filesystem and active Grafana, Prometheus and Alertmanager. A separate Git-workstation restore receipt is published in this repository.

**Scope.** Network access, external shares, account sessions and complete site recovery require their own tests.

## Data analysis practices demonstrated

| Practice | Application in DAEMON |
|---|---|
| Data modeling | Normalize events, services, workloads and dependency relationships into bounded schemas. |
| Entity resolution | Resolve system names from inventory while retaining original event references. |
| Temporal joins | Apply defined time windows to flow and DNS associations. |
| Data quality | Track freshness, truncation, missing sources, counter resets and collection failures. |
| Confounder handling | Distinguish forwarded duplicates, expected probes and signatures in transferred content. |
| Measurement | Record packet-loss intervals, response observations and reclaimed storage with units and scope. |
| Reproducibility | Publish synthetic tests, dated receipts and source references. |
| Uncertainty | Separate observation, interpretation and unverified hypotheses. |

This work demonstrates applied security analytics and data engineering. No trained predictive model, causal experiment, statistical accuracy benchmark or machine-learning deployment is claimed.

Related: [Project home](../../README.md) · [Capabilities](capabilities.md)
