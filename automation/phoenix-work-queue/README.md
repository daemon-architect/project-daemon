# Phoenix work queue — R50

**Current Phoenix release: R50** · [Release record](https://github.com/daemon-architect/project-daemon/releases/tag/phoenix/R50) · [Current manifest](../../releases/phoenix/R50.json).

Work queue is part of Phoenix R50; it has no separate application version. Introduced 18 October 2026. Open **Records → Work queue**, `/#workqueue`. The existing authenticated reminders API now has a usable planning interface: add/edit titles and notes, select priority, due date and Backlog/Next/In progress/Deferred/Completed/Cancelled status. Ten entries per page, status filters, and an editor at the current viewport avoid endless scrolling. Escape and clicking the backdrop close the editor. Existing reminders are preserved; older entries without priority metadata are explicitly labeled as needing status review.

The agreed independent update-staging VMs are deferred. Marking them Next is a planning choice, not deployment authorization or a scheduled infrastructure action. The migration, patch acceptance, RelayX maintenance and source-release coverage are tracked separately. This is not an automatic reconciliation of every historical Markdown record.

## Implementation and persistence

[work-queue.js](work-queue.js) integrates with the existing page map, Records navigation, render map and `workQueue: reminders` data dependency. The existing request helper uses `/api/v1/reminders`. [reminders.py](reminders.py) preserves the existing storage location `/opt/daemon/state/phoenix/reminders/items.json` and `audit.jsonl`. Writes use the existing file lock, atomic replacement and size/enum validation. Edits include the last observed timestamp; stale edits fail rather than overwrite a newer session. Audit entries record action, item ID, time, status and priority. No delete endpoint or command execution was added.

The existing API enforces authenticated HTTPS and mutation-origin/header checks. The web user retains only its existing reminders write path; no root or host-manager capability was granted. The module update required a brief restart of Phoenix API, not its workers, NAS systems, switch or migration. Local checkpoints retain the previous module, queue file and frontend target. A frontend rollback must preserve operator edits; do not blindly restore an old queue file.

[Four backend tests](test_queue.py) cover persistence, conflicting edits, validation and old complete/reopen compatibility. [Live browser evidence](../../evidence/2026-10-18-work-queue.json) covers authentication, editing, reload persistence, filtering, mobile layout and editor behavior. A completed acceptance reminder records the real mutation check; no infrastructure operation ran. Historical screenshot: [initial deferred-work view](../../docs/screenshots/phoenix-work-queue.png), captured before R46. Its dated version label is superseded. Historical release-panel screenshot: [R46 history panel](../../docs/screenshots/phoenix-reconciled-history.png).

## Current release and verification

R47 adds [older-browser sign-in compatibility](../phoenix-browser-compatibility/README.md). The original queue acceptance and R46 history screenshot below remain historical evidence.

[Current release pointer](../../releases/phoenix/current.json) identifies **R50**, tag `phoenix/R50`, and its [39-file manifest](../../releases/phoenix/R50.json). The [retained-build ledger](../../releases/phoenix/history.json) contains 47 retained artifacts, including historical previews. This is a reconstructed retained-artifact sequence, not a semantic version or a count of all production deployments.

[Browser acceptance](../../evidence/2026-10-18-release-history.json) verified the header, 46 history entries and desktop/mobile interaction. All 39 deployed fingerprints matched. To check the current release on the deployment host:

```sh
python3 verify_release.py /var/lib/daemon/phoenix-release-manifests/R50.json
```

Expected: `matches: true`, 39 checked files. A mismatch requires investigation; hash identity does not establish security or complete rebuild coverage.

## Release workflow

Append the next revision to the ledger without renumbering existing entries. Update the header, history panel, API release metadata, current pointer, tested manifest and immutable Git release together. The manifest generator requires an explicit revision; it must never silently reuse a historical version. Review sanitized source and dependencies, test staged files, preserve compatible rollback checkpoints and operator data, verify deployed hashes, then publish reviewed changes and the annotated tag. Never move a published tag. Use `test_release_metadata.py` to catch documentation/pointer drift before publication.

## Historical records — not current instructions

| Historical identifier | Meaning |
|---|---|
| `2026.10.18.1` | First fingerprint baseline; superseded by R46. |
| `1.0.0` | Arbitrary label subsequently rejected and superseded by R46. |

Original manifests, screenshots and Git tags remain audit evidence. [version_ui.py](version_ui.py) is the historical 1.0.0 transformation, not the current deployment procedure. [reconcile_history.py](reconcile_history.py) records the one-time history reconciliation. Do not rerun either historical transformation as a new release.

## Remaining limitation

Full clean-room rebuild coverage remains incomplete: some historical modules and environment-specific deployment configuration are not yet in the sanitized source tree. Fingerprints are artifact identities, not substitutes for missing source. Earlier retained builds have not been re-tested as current rollback candidates.
