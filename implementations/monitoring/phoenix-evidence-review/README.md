# Phoenix evidence and interface review

Phoenix R69.8 corrects misleading freshness and page-status behavior without relaxing the underlying evidence deadlines. A copied report no longer becomes fresh merely because its file date changed. The operator can distinguish unavailable requests, old observations, future clocks and data waiting for an open control to close.

[Findings and dependency trace](FINDINGS.md) · [Rebuild and rollback commands](RUNBOOK.md) · [Actual source](source/) · [Source index](source-index.json) · [Dated acceptance](acceptance.json) · [Pinned overlay inputs/outputs](overlay-manifest.json) · [Phoenix handbook](../../../docs/infrastructure/phoenix.md)

## What changed

| Path | Before | R69.8 |
|---|---|---|
| Producer → API → UI | Some readers ignored the producer observation, used copied-file time or accepted future clocks. | Stable timestamp precedence, seconds/milliseconds/ISO support, five-second clock tolerance, explicit unknown/file evidence and preserved stale/unavailable flags. |
| Current-page status | A failure cached from another workspace could taint the current page; a load or deferred render could claim completion. | Status uses only registered sources for the current view and says loading, failed, missing or view kept open. Loaded requests do not establish underlying system health. |
| Refresh | A pointer anywhere over the workspace could freeze rendering; only window scroll was restored. | Open menus, dialogs, inputs, links/buttons under the pointer, selection and map drag retain their state; idle workspace hover permits refresh. Both scroll containers are retained. |
| Atlas checks/rollout | Stage gates consumed feeds that their page had not requested. | The source loader deduplicates registered stage dependencies for these two views. Observed/design views keep their smaller scope. Gate acceptance is not fabricated. |
| Service links | One dependency panel escaped its URL but did not validate its scheme. | Shared HTTP(S) validation rejects executable schemes, URL credentials, protocol-relative and backslash forms. Intended HTTP Range services remain usable. |
| Legacy world endpoint | A fixed eight-node compatibility model could claim to be observed topology. | Its schema remains compatible but explicitly partial/non-authoritative; current Atlas reads inventory/environment instead. |
| Storage design text | Fixed port/member prose could contradict later observations. | Installed NIC/bond/port claims point to current observed storage-fabric evidence. No network configuration changes. |

## Verification

On 31 October 2026, 30 Python and 36 JavaScript regressions passed against the actual deployed contracts. Fifty authenticated read-only page/viewport checks covered 25 destinations at 1440 px and 390 px: HTTP 200, no recorded JavaScript error, horizontal overflow, undefined/NaN display or busy-refresh residue. Browser-only failure/future-clock responses proved page isolation, explicit clock mismatch and preservation of open details. Anonymous inventory, health and operations requests still return 401; session metadata returns 200.

The published reconstruction was also checked against the original local R69.7 inputs and final deployed hashes. Eight additional isolated tests cover the published rollback helper; they do not claim a second production deployment or a destructive recovery exercise. See the dated receipt for exact scope. Browser automation bypassed certificate trust; native API readiness separately verified the lab CA and hostname. No screenshots or raw application responses are published.

Independent MON still represents 19 source contracts. Collector supervision and workflow execution are healthy in the dated check, with no unavailable registered hosts. Three integrity findings remain visible and alarmed. Update activation, sustained seven-day operation, application/recovery acceptance and broader remediation remain separate requirements. This review is not a malware clearance or whole-environment security attestation.

## Reconstruction scope

This is a hash-pinned **existing-install R69.7 → R69.8 overlay**, not a clean Phoenix installation. It supplies the actual shared helpers, exact narrow transformations, extracted contract bodies, tests, build/deploy tools and rollback. Site-specific full API/frontend bundles and protected configuration remain local. A different starting hash must stop for review; do not bypass it. Complete Phoenix source/configuration separation and an isolated clean-controller rebuild remain incomplete.

No additional runtime daemon, port, package, scanner or external service was added. Existing producers, freshness limits, authentication, CSRF policy, operation brokers, update permits and protected management paths retain their scope. Only the Phoenix API was restarted during deployment and correction; media applications were not restarted.
