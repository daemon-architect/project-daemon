# Recovering the implementation behind the documentation

[Start here](README.md) · [Published components](showcase/component-index.md)

The lab is the evidence source. Missing publication is a collection and review task, not evidence that an implementation does not exist. Read-only recovery began on 24 October 2026 with the deployed controller: 57 Python modules and 196 service/timer definitions were inventoried locally using AST parsing and allowlisted systemd metadata. No source module was executed. The full local inventory is not blindly exported.

## Recovered in this change

The [traffic simulator API and controller](../implementations/traffic-simulator-recovered/README.md) now have real source, provenance hashes, observed timer metadata, profile/protocol details and documented side effects. This closes the missing controller-source gap; guest provisioning and live acceptance remain distinct work.

## Collection order and acceptance

| Area | Recover from the actual system | Completion evidence |
|---|---|---|
| Phoenix | Deployed web/API/worker source, units, reverse proxy structure, configuration schema, ownership and brokers | Sanitized build/deploy inputs, dependency order and isolated install checks |
| Traffic simulation | Controller source (recovered), guest generator, GHOSTS version, confinement, services and fixtures | Supported protocol matrix, reproducible setup and isolated event receipts |
| Infrastructure | Host inventories, network/interface policy, storage mounts and dataset/share policy | Cross-host path agreement and reviewed parameterized templates |
| Security/PKI | Collectors, source-to-index routing, detection rules, renewal owners and trust bootstrap | Positive/negative delivery and trust receipts with scope stated |
| Media | Service placement, processing workers, schedules and approved configuration structure | Dependency-aware deployment and synthetic acquisition/import checks |
| Recovery | Backup owners, retention, restore workers, boot/storage dependencies | Isolated component restoration and ultimately full rebuild acceptance |

Each item must link actual recovered source/configuration to its guide and dated result. Secrets, raw databases, private content, packet payloads and unreviewed appliance exports do not belong in Git. Sanitization may require explicit placeholders and independently provisioned secrets; it must not silently omit a dependency needed to rebuild.

Read-only discovery can establish installed versions, code, dependencies and schedules. It cannot prove that a fresh installation or disaster recovery succeeds. Those claims require separately scoped isolated execution and must not be fabricated from file presence.

## Phoenix startup recovery — 24 October

[Recovered source and configuration](../implementations/phoenix-startup-recovery/README.md): session authentication, broker authentication, TLS transport, privileged ACL preparation and the primary service plus eight overrides. Effective identity/process checks resolve the misleading root base-unit declaration. Six synthetic offline tests passed. Full frontend/API source, complete request dispatch, feature deployment and isolated installation remain outstanding. The initial access-policy function is now recovered below.

## Phoenix application recovery and documentation reconciliation

Thirty-nine deployed application files have been recovered into protected local review. The [access-policy excerpt, route-literal map and twelve tests](../implementations/phoenix-access-recovery/README.md) are now published. [Documentation reconciliation](../implementations/phoenix-access-recovery/DOCUMENTATION-AUDIT.md) records corrections and remaining inputs. Full source publication and isolated installation remain incomplete.

## Additional recovered implementation — 2026-10-24

Published the [native browser API client](../implementations/phoenix-client-recovery/README.md) with seventeen offline checks and the [deployed media cleanup workers](../implementations/plex-orphan-cleanup/README.md) with eight guard/integration tests, service/timer, aggregate receipt and genuine R64 screenshots. Full frontend, collector and clean-install acceptance remain pending; this is component evidence, not a completed rebuild claim.

## Staging broker dependency recovered

Published the [actual fixed-action client/broker](../implementations/phoenix-broker-recovery/README.md), effective unit properties, operation-attribution helper and twelve passing isolated tests. Socket restrictions do not automatically extend to services started through systemd. The remaining staging action, collector/frontend recovery and isolated full installation remain incomplete. No production change was needed.

## Task-board source recovered

Published [deployed task persistence](../implementations/phoenix-records-recovery/README.md), twelve isolated tests and rebuild prerequisites. Full frontend/collector recovery, portable configuration and isolated full installation remain incomplete.

## Task persistence remediation

[Current R65 source and handler change](../implementations/phoenix-records-hardening/README.md) supersede the earlier no-fsync and optional HTTP conflict checks. Direct Python callers retain compatibility; full isolated rebuild acceptance remains pending.

## Connected evidence APIs recovered

Published [four deployed modules](../implementations/phoenix-evidence-recovery/README.md) with source-match verification, sixteen synthetic-state tests and collector/worker dependency limits. No exercises or resets were run. Complete collectors, portable configuration and isolated whole-application acceptance remain pending.

## Scanner dependencies recovered

Published the [scanner backend and maintenance bundle](../implementations/phoenix-scanner-recovery/README.md) with current schedules, directory permissions, engine hashes, disabled examples and fifteen offline checks. Engine artifacts, complete UI/config inputs and isolated full-system acceptance remain dependencies; no scan or download was run for this collection.

## Scanner frontend recovered and corrected

The [deployed R66 scanner interface](../implementations/phoenix-scanner-ui/README.md) now accompanies its backend bundle. Its evidence view was changed from a bottom-of-page section to a dialog. Remaining command-center frontend, engine acquisition/configuration and isolated full rebuild acceptance are still pending.

## Scanner engine identity verified

The [engine provenance bundle](../implementations/phoenix-scanner-provenance/README.md) records matching live binary hashes, historical publisher/antivirus receipts and original acquisition source. A hardened pinned installer and isolated complete rebuild acceptance remain pending.
