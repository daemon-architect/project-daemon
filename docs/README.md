# Start here

[Project home](../README.md) · [Current status](CURRENT-STATUS.md) · [Historical archive](archive/README.md)

Choose a question below. Each route leads directly to the relevant system, code and proof; chronology is kept separately.

| I want to… | Start with | Implementation / acceptance |
|---|---|---|
| Understand how the lab connects | [Architecture and workflow diagrams](showcase/architecture.md) | [Topology observations](../evidence/2026-10-24-topology/README.md) |
| Understand a physical system | [Forge](infrastructure/forge.md), [storage](infrastructure/storage.md), [RelayX](infrastructure/relayx.md), [Cerberus](infrastructure/cerberus.md) | [Hardware and OS inventory](inventory/README.md) |
| Understand Phoenix | [Control plane and request flow](infrastructure/phoenix.md) | [Source catalogue](showcase/component-index.md), [screenshots](screenshots/README.md) |
| Follow a detection | [Security pipelines](infrastructure/security.md), [workbench](showcase/security-workbench.md) | [IOC worker](../automation/investigations/README.md), [delivery checks](../implementations/enterprise-delivery-proof/README.md) |
| Run or extend training | [Full Range guide](showcase/range.md) | [Exercises](../automation/range-exercises/README.md), [scoped scanner](../automation/scanner-environments/README.md) |
| Understand unattended maintenance | [Operations](infrastructure/operations.md), [updates](infrastructure/system-updates.md) | [Readiness gates](../automation/internet-update-readiness/README.md), [runtime acceptance](../implementations/enterprise-runtime-acceptance/README.md) |
| Understand media processing | [Acquisition-to-playback path](showcase/architecture.md#7-media-is-a-dependency-pipeline-not-one-vm) | [Bandwidth analysis](../implementations/phoenix-bandwidth-activity/README.md), [signature updates](../automation/media-signature-updates/README.md) |
| Rebuild or recover | [Runbooks](runbooks/README.md), [implementation inputs](IMPLEMENTATION.md) | [Restore procedure](../implementations/enterprise-runtime-acceptance/RESTORE-RUNBOOK.md), [evidence map](showcase/evidence-map.md) |
| Evaluate the project | [Engineering decisions](showcase/engineering.md), [case studies](showcase/case-studies.md) | [Source/result map](showcase/evidence-map.md), [remaining gaps](showcase/evidence-map.md#documentation-gaps-that-are-still-real) |

## Read evidence correctly

- **Current observation:** a dated read-only measurement, not a permanent state.
- **Accepted implementation:** a dated result with a stated test scope.
- **Historical:** a preserved earlier checkpoint; consult current guidance before acting.
- **Planned or unverified:** no successful execution is implied by a document or source file existing.

The [64-component catalogue](showcase/component-index.md) is the code directory. The [evidence map](showcase/evidence-map.md) connects claims to results. Neither replaces full rebuild acceptance, which remains incomplete.

## Repository layout

| Path | Purpose |
|---|---|
| `docs/infrastructure/` | System roles, operating boundaries and dependencies |
| `docs/showcase/` | Current architecture, workflows, engineering and evidence navigation |
| `docs/runbooks/` | Ordered routes into deployment, testing and recovery procedures |
| `automation/`, `implementations/` | Published scripts, configuration structure and component runbooks |
| `tests/`, `evidence/` | Tests and dated, sanitized receipts |
| `docs/screenshots/`, `docs/diagrams/` | Genuine interface captures and explicitly authored diagrams |
| `docs/archive/` | Historical narratives removed from the current reading path |

Source paths stay stable so existing scripts and documentation consumers continue to work. [Maintenance contract](MAINTAINING.md).

[Implementation recovery: collected source and remaining reconstruction work](RECOVERY-OF-IMPLEMENTATION.md).
