# Findings, consumers and limits

Review date: 31 October 2026. Findings below describe corrected code paths, not confirmed compromise.

| ID | Finding | Affected dependencies and correction | Evidence |
|---|---|---|---|
| P01 | Generic telemetry ignored `observed_at` and could substitute a copied file date. | `telemetry()` → health/legacy state/API consumers. `artifact_time()` honors the first present producer field; invalid explicit observations remain invalid. A file timestamp remains file evidence. | Actual telemetry/health contract tests for copied, absent, invalid and future observations. |
| P02 | One-sided age checks accepted future observations; wrappers could clear an existing stale flag. | Nine server envelopes plus alert lookup/recovery use `observation_stale()`; the generic helper also preserves upstream stale/unavailable and rejects malformed flag types. Producer intervals and maximum ages unchanged. | Python time/envelope tests, real API GETs; browser-only future Services response. |
| P03 | Frontend freshness clamped negative age to zero and could fall through an explicit unknown. | Shared helper imported by command, investigation and environment modules; versioned imports/index updated together. Clock mismatch is warning, never current. | JavaScript helper tests and live desktop/mobile simulated future timestamps. |
| P04 | Footer combined failures across pages and overstated completion. | `neededSources()` → request cache/failure set → `pageDataStatus()` → footer/connection label. Scoped loading/missing/deferred states are distinct from infrastructure health. | Cross-page simulated 503; deferred refresh; signed-out bootstrap regression. |
| P05 | Broad workspace/navigation hover prevented normal refresh. | Interaction guard, pending render, workspace/window scroll. Actual controls remain protected, not the entire idle workspace. | Seven interaction regressions; open-details refresh at desktop/mobile. |
| P06 | Atlas stage feeds were read without page dependencies. | Checks/rollout source selector now unions registered `rolloutStages[].sources`; other views avoid the extra load. Existing subview event handler retained. | Seven dependency tests; deployed checks/rollout views. Source freshness does not prove the stage passed. |
| P07 | Dependency service URL used HTML escaping without scheme validation. | Environment dependency panel now imports shared `safeURL()`. Credentials, executable protocols, protocol-relative and backslash forms rejected; HTTP Range services retained. | URL helper tests, module syntax checks and actual inventory/service/dependency views. No external destination was opened as a test. |
| P08 | Legacy fixed world model overstated confidence. | `/api/v1/world` retains its compatibility shape but marks partial/non-authoritative, identifies `/api/v1/environment` as replacement, and keeps stale node state unknown. Current Atlas remains inventory/environment-backed. | Extracted actual world tests; live Atlas count/schema inspection. |
| P09 | Storage design prose encoded aging member/port facts. | Descriptive text now directs readers to observed storage-fabric evidence; provider relationships and hardware were not changed. | Exact overlay precondition/output hashes and deployed design view. |

## Review coverage

Inspected 28 first-party API Python modules, all 12 main frontend files and the standalone security, tools and exercise workspaces. Traced auth, CSRF, broker boundaries, timestamp helpers and view-source dependencies; browser traversal used real deployed data with non-login mutations blocked. The main inventory inspection contained 41 guests and one active hypervisor; these are dated counts, not persistent invariants.

A bounded AST check found no `shell=True`, `os.system`, `eval`, `exec`, pickle loading, disabled TLS context or `verify=False` calls in those 28 API modules. Pattern absence is not a complete security proof. Third-party CyberChef assets, every upstream dependency/CVE, every control outcome and all possible operator interactions were not exhaustively audited. No scan, console, terminal, power, reset, restore or broker operation was executed for acceptance.

## Deployment corrections

An initial readiness probe incorrectly assumed a different listener and unauthenticated health contract; automatic rollback restored the prior files. Native readiness was corrected to trusted HTTPS `/api/v1/session`; unauthenticated `/api/v1/health` returning 401 is expected.

Browser testing then caught a new startup-order defect in the status renderer before sign-in. The final renderer avoids late module bindings while signed out; two bootstrap regressions and a real fresh sign-in pass cover the correction. A final generic-reader follow-up preserves producer-declared stale flags. These corrections required bounded Phoenix API restarts; no media service was restarted. Intermediate frontend checkpoints are historical and must not be used as the pre-review rollback target.
