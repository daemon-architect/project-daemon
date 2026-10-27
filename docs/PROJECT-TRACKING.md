# Project DAEMON delivery tracking

> **Status reconciled 22 October 2026:** Migration status and rebuild scope are reconciled to later implementation evidence; dated bootstrap instructions remain below. [Current delivery status](CURRENT-STATUS.md).

The repository is the implementation and rebuild source of truth. Issues define work, dependencies and acceptance. A linked GitHub Project will organize those issues without replacing implementation evidence.

## Current setup

[Open the private Project DAEMON board](https://github.com/users/daemon-architect/projects/1). GitHub authorization is verified. The board is linked to this repository and uses a Delivery board view with the six workflow statuses below. Issue #57 is complete; issue #58 remains In progress because isolated full rebuild acceptance is still outstanding. Privacy, repository linkage, issue membership and statuses were checked through the GitHub API. The board link was introduced in Phoenix R49; later published implementation records extend through [R69](../implementations/proxmox/hypervisor-updates/README.md). Phoenix provides a verified direct Project board link from Records and its Git view, alongside the Work queue link.

- [Encrypted storage migration](https://github.com/daemon-architect/project-daemon/issues/57) — complete; encrypted production, scheduled recovery, isolated controller restore and subsequent original retirement have recorded acceptance.
- [Rebuild reproducibility](https://github.com/daemon-architect/project-daemon/issues/58) — in progress; the two-node resource inventory is published; remaining configuration/bootstrap inputs and isolated full rebuild acceptance are pending.

## Deployed workflow

Backlog → Ready → In progress → Blocked → Verification → Done.

Each issue carries scope, dependencies and acceptance criteria, with links to implementation PRs and verification evidence. Done requires deployed acceptance and current rebuild documentation; a merged PR alone is insufficient. Preserve original recovery paths until acceptance gates pass.

Inspect existing boards before creating one. Use the existing repository owner, make the board private before adding items, link the repository, configure statuses and add the existing issues. Verify privacy, linkage, membership and statuses. Do not change repository visibility. Once verified, add a direct link in Phoenix Records rather than an independently maintained duplicate task status.

## Authorization and bootstrap

Use installed GitHub CLI help to confirm supported options:

```bash
gh project list --owner daemon-architect --format json
gh project create --help
gh project edit --help
gh project link --help
gh project field-create --help
gh project item-add --help
```

The account owner must authorize missing Projects access interactively:

```bash
gh auth refresh -h github.com -s project
```

Never export tokens or authorization codes. Use verified board and field identifiers, not assumed numbers. Do not announce board availability until its access and contents are verified.

## Rebuild acceptance and recovery

A reproducible environment requires hardware/OS inventory, dependencies, sanitized configuration, installation commands, script purpose and schedules, secure secret-input procedures, operations, recovery and an isolated rebuild demonstration. Data backups and private keys remain outside Git.

Review issue bodies, board content and artifacts for secrets and excluded private information before publication. Do not export real WAN/VPN addresses. If the board is unavailable, issues and implementation remain usable. Rollback of tracking is removing navigation or unlinking the board while retaining issues and evidence; do not erase history to repair tracking.
