# Git workspace and project publication

[Home](../../README.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

DAEMON-GIT-01 is the dedicated development/publication workspace; GitHub hosts the established private `daemon-architect/project-daemon` repository. Keeping source remotely improves availability of rebuild inputs, but does not replace workload data, configuration/key recovery or a proven rebuild. [Project tracking](../PROJECT-TRACKING.md), [documentation contract](../MAINTAINING.md).

## Platform and workflow

The dated inventory records Debian 13, 4 vCPU and 8 GiB memory on Forge-01. [Resource/OS evidence](../../implementations/proxmox/rebuild-inventory/GUESTS.md). GitHub authorization is used only through the established protected mechanism. Credentials and remote account recovery remain outside published files.

The working sequence is source/evidence inspection → isolated branch/worktree → scoped implementation and documentation → tests and exact outgoing diff review → sanitization → normal pull request/merge → remote artifact verification. A local commit is not a completed GitHub update. Routine transient statuses and unreviewed workspace dumps do not belong in the repository.

## Where a reader goes

| Question | Entry point |
|---|---|
| What is installed and connected? | [Systems](README.md), [connections](connections.md), [architecture](../showcase/architecture.md) |
| Why this implementation? | [Engineering decisions](../decisions/README.md) |
| What does a script do? | [Automation walkthroughs](../reference/automation.md), then source/runbook/tests |
| Where are all component files? | [Source catalogue](../showcase/component-index.md) |
| Can it be rebuilt? | [Build & operate](../IMPLEMENTATION.md), [contract](../REBUILD-CONTRACT.md), [current acceptance](../CURRENT-STATUS.md) |
| What changed and what remains? | [Current status](../CURRENT-STATUS.md), [dated history](../delivery-history.md), [private board](../PROJECT-TRACKING.md) |

## Significant-change documentation

Update the affected system, both ends of changed connections, dependencies, automation explanation, source/configuration/runbook and acceptance. Keep dated evidence identifiable. Do not append a newer success below a contradictory current headline. [System-reference checks](../../tests/verify_system_documentation.py) and [link checks](../../tests/verify_documentation.py) catch missing primary names, guide paths, decisions and link targets; they do not certify factual correctness or replace human review.

The repository remains private; source publication is still treated as outbound disclosure. Review exact text, filenames, metadata and image pixels, using automated detection only as supplemental evidence. Secret values are explicit placeholders. Historical exports are not considered audited unless actually reviewed.

## Recovery and limits

Clone source through authorized GitHub access onto a suitable replacement workspace, then follow per-component requirements; a clone does not recreate protected credentials or VM data. The Git VM has its own backup/security enrollment and patching evidence. [Security assurance](../../automation/enterprise-security-assurance/README.md) records the targeted official GitHub CLI upgrade; those historical versions are not a claim of current vendor latest.

Use [the existing board](../PROJECT-TRACKING.md) rather than creating a competing project record. The current rebuild issue remains open until an isolated end-to-end acceptance succeeds. Git can describe and preserve a component without proving it was deployed or that it is currently healthy.
