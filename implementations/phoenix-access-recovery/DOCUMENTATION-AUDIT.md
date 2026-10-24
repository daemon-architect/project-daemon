# Documentation reconciliation — 24 October 2026

This review checked the Phoenix infrastructure guide, engineering trust model, startup recovery package, runbook index and implementation recovery register against recovered deployed source. It is not an audit of every historical file in the repository.

| Finding | Evidence | Documentation action |
|---|---|---|
| Base unit identity differs from the actual API | Prior effective unit and process receipt establishes phoenix-web | Preserve the eight-drop-in requirement; do not use root base unit as a build recipe |
| TLS helper does not enforce the entire access policy | Handler.access recovered from deployed server | Link exact decisions and twelve offline tests |
| Public page shell is not an authenticated API | Public-path branch precedes session requirement | Explain public assets separately from protected data |
| Plaintext loopback reads are explicitly trusted for selected API paths | Loopback branch excludes console prefix and mutations | Qualify the trust model; do not generalize broker authentication to all local reads |
| Origin presence is not mandatory | Missing Origin is accepted with required operation header and session | Describe matching when supplied, not mandatory Origin validation |
| Complete handler-policy discovery was listed as missing | Access function now recovered and tested in isolation | Close this narrow gap; retain full dispatch/installation acceptance as pending |
| Recovery package is not a full installer | Frontend and full imported module set are not published as one reviewed build | Keep reconstruction status incomplete; do not add unsupported deployment commands |

## Remaining evidence work

- Finish reviewing recovered frontend/server source and all imported modules before publishing a complete build.
- Reconcile active source versions with existing component snapshots and any duplicated helpers.
- Trace each feature's worker, unit, configuration, data owner and receipt to its UI/API entry.
- Validate static-asset selection, HTTP dispatch, broker boundaries and queue ownership in an isolated full application.
- Recover exact package/version installation inputs and omitted environment configuration as reviewed templates.

Protected local review contains 39 recovered application files. Local recovery is not publication or rebuild acceptance. The source map includes literal route comparisons and prefixes, not a claim that every listed endpoint has passed a live test.
