# Documentation and component maintenance

[Start here](README.md) · [Publication controls](showcase/maintenance.md)

A significant change is incomplete until its affected documentation, dependencies and evidence have been reconciled. Do not append a diary entry as a substitute for updating current guidance.

## Component contract

Every new or substantially revised component guide should answer, in this order:

1. **Purpose and operator outcome:** what problem it solves and what someone can do.
2. **Placement and dependencies:** host/OS/version evidence, upstream and downstream services, ports and trust boundaries; a diagram when it clarifies the path.
3. **Implementation:** direct source, configuration schema, service/timer ownership and exact supported entry points.
4. **Deployment and operation:** prerequisites, commands grounded in checked-in implementation, expected results and schedules.
5. **Verification:** test commands, dated receipts, failure cases and the limits of what passed.
6. **Recovery:** stop conditions, rollback and recovery prerequisites.
7. **Status:** deployed/accepted, historical, planned or missing; do not turn source presence into operational proof.

Use explicit placeholders for protected values. Missing inputs must be marked **MISSING**, not invented. This is the required standard for future updates; it is not a claim that every older component already meets it.

## Change checklist

- Trace renamed paths, service identifiers, consumers, schedules and links before editing.
- Update current guides and status where the evidence changes; preserve older receipts with their original dates.
- Add implementation, relevant tests and actual captures when they explain the result. Label diagrams separately from screenshots.
- Update the component catalogue and claim-to-result map when capabilities change.
- Review the complete outgoing diff and artifacts for sensitive content, including filenames and image pixels. Automated checks supplement human review.
- Run `python3 tests/verify_documentation.py` and `git diff --check` from the repository root; run component-specific tests when implementation changes.
- Publish through a reviewed pull request to the existing repository. Record the merged commit and any unresolved publication or verification gaps.

## Archive and rollback policy

Move superseded narratives into `docs/archive/`; retain provenance and point to current replacements. Update relative links and incoming references. Do not move executable source, active runbooks or raw acceptance receipts merely to make the root look smaller.

The `documentation-baseline-2026-10-24` tag preserves the state before this navigation renewal. Use it for comparison; do not force-reset shared history. If rollback is necessary, revert the renewal merge through a normal reviewed change. Repository history and existing releases remain intact.

[Historical archive](archive/README.md) · [Current delivery status](CURRENT-STATUS.md).

## Reader navigation

Keep the same primary reading path: Network → Systems → Services → Build & operate → Status. The homepage introduces these routes; component indexes are references, not the first page a visitor must decipher. Use concrete system and service names. Put dates beside measurements; avoid undated counts and release headlines.

Current summaries belong in CURRENT-STATUS.md. Dated delivery checkpoints belong in delivery-history.md. Update the affected system guide when recording a new outcome; preserve historical procedures with a clear date and a link to the current summary. Keep old source paths and anchors working when reorganizing documentation.


## System and automation documentation contract

A significant change is complete in documentation only when its system handbook, upstream/downstream connections, affected script explanation, acceptance and current summary agree. Each map name needs a direct system destination. Physical inventory includes every commissioned host; historical counts must identify collection date and node scope. An earlier empty-host receipt must not override later workload acceptance.

For a script, document its problem/decision, target execution host, inputs and private prerequisites, trigger, reads/writes, guards, produced receipt, consumers, expected result, failure/stop behavior and rollback limits. Link the actual source and tests, not only a description. Use exact invocation from the implementation runbook; do not invent an installer or successful deployment. If source is missing, identify the missing artifact and keep it out of rebuild-complete claims.

Keep fixed line references aligned when source changes; prefer named function descriptions alongside source links. Run the documentation verifier and system-reference checks. Review the exact outgoing artifact and preserve dated receipts instead of rewriting them as current measurements.
