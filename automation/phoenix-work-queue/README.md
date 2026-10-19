# Phoenix work queue and release baseline

Deployed 18 October 2026. Open **Records → Work queue**, `/#workqueue`. The existing authenticated reminders API now has a usable planning interface: add/edit titles and notes, select priority, due date and Backlog/Next/In progress/Deferred/Completed/Cancelled status. Ten entries per page, status filters, and an editor at the current viewport avoid endless scrolling. Escape and clicking the backdrop close the editor. Existing reminders are preserved; older entries without priority metadata are explicitly labeled as needing status review.

The agreed independent update-staging VMs are deferred. Marking them Next is a planning choice, not deployment authorization or a scheduled infrastructure action. The migration, patch acceptance, RelayX maintenance and source-release coverage are tracked separately. This is not an automatic reconciliation of every historical Markdown record.

## Implementation and persistence

[work-queue.js](work-queue.js) integrates with the existing page map, Records navigation, render map and `workQueue: reminders` data dependency. The existing request helper uses `/api/v1/reminders`. [reminders.py](reminders.py) preserves the existing storage location `/opt/daemon/state/phoenix/reminders/items.json` and `audit.jsonl`. Writes use the existing file lock, atomic replacement and size/enum validation. Edits include the last observed timestamp; stale edits fail rather than overwrite a newer session. Audit entries record action, item ID, time, status and priority. No delete endpoint or command execution was added.

The existing API enforces authenticated HTTPS and mutation-origin/header checks. The web user retains only its existing reminders write path; no root or host-manager capability was granted. The module update required a brief restart of Phoenix API, not its workers, NAS systems, switch or migration. Local checkpoints retain the previous module, queue file and frontend target. A frontend rollback must preserve operator edits; do not blindly restore an old queue file.

[Four backend tests](test_queue.py) cover persistence, conflicting edits, validation and old complete/reopen compatibility. [Live browser evidence](../../evidence/2026-10-18-work-queue.json) covers authentication, editing, reload persistence, filtering, mobile layout and editor behavior. A completed acceptance reminder records the real mutation check; no infrastructure operation ran. Screenshot: [deferred work](../../docs/screenshots/phoenix-work-queue.png).

## Release control

The repository previously held curated Phoenix changes but no Phoenix release tags. Timestamped release directories and feature commits were insufficient for exact deployed-version traceability.

The first explicit baseline is **2026.10.18.1**, tag `phoenix/2026.10.18.1`. Its [manifest](../../releases/phoenix/2026.10.18.1.json) fingerprints 39 deployed frontend and API code files. The queue shows the version and release link; the normal footer also identifies the baseline. [release_manifest.py](release_manifest.py) collects code fingerprints and [verify_release.py](verify_release.py) checks them without displaying contents. Runtime data, secrets and configuration contents are excluded.

On CTRL, compare a reviewed manifest with deployment:

```sh
python3 verify_release.py /var/lib/daemon/phoenix-release-manifests/2026.10.18.1.json
```

Expected: `matches: true`, 39 checked files. Failure means drift or a wrong baseline; investigate before release or rollback. A hash match is not a security audit.

Subsequent release process: assign a new calendar version; review sanitized source/diff and dependencies; run tests; stage a retained frontend release plus checkpoint changed API modules; validate authentication and existing routes; capture deployed hashes; publish the reviewed manifest, acceptance and source changes; create an immutable annotated Git tag and release record; verify remote commit and deployed identity. Never force-move a published tag. Reject claims of a clean release when tested artifacts do not match deployment. Rollback uses the recorded retained frontend and compatible API checkpoint, with queue state preserved and post-rollback checks.

**Remaining source-coverage gap:** this tag identifies the exact deployment but is not a full clean-room rebuild package. Some historical application modules, environment-specific configuration and deployment machinery remain outside the curated source exports. The work queue keeps source/configuration separation and full reproducible-release coverage in progress. Do not publish raw production files or claim a fingerprint manifest supplies missing source. Full retained code remains on the protected production host; current Git contains reviewed implementation and identity evidence.


## Explicit semantic version — 1.0.0

The dated baseline was not an obvious version indicator. The header now shows **Version 1.0.0** on every workspace; clicking it opens release history with the date separated from the version. The prior dated tag remains intact. Future versions use major.minor.patch: incompatible changes, compatible capabilities, and fixes respectively.

[Version UI transformation](version_ui.py), [deployment manifest](../../releases/phoenix/1.0.0.json), [browser acceptance](../../evidence/2026-10-18-version-ui.json) and [actual release panel](../../docs/screenshots/phoenix-version-history.png). All 39 live code hashes matched. Desktop/mobile checks passed, including dialog closure, no horizontal overflow and no JavaScript errors. No service restart or infrastructure operation. Full reproducible-source coverage remains in progress.


## Reconciled retained-release history — R46

The 1.0.0 label was arbitrary and is superseded. Inspection found 45 retained frontend build directories, older named deployment receipts, and only two recently introduced Git release tags. No established semantic-version sequence was found in those records. **R46** therefore identifies the next retained-artifact revision, not a claim of 46 production releases or an invented semantic major version. Earlier artifacts include previews and have not been re-tested as current rollback candidates.

[Complete retained ledger](../../releases/phoenix/history.json) preserves original names, timestamp provenance and historical index hashes. [Reconciliation code](reconcile_history.py), [R46 manifest](../../releases/phoenix/R46.json), [browser receipt](../../evidence/2026-10-18-release-history.json) and [actual panel](../../docs/screenshots/phoenix-reconciled-history.png) support the change. The live header and panel show R46; all 46 entries rendered, desktop/mobile checks passed and all 39 live code hashes matched. Existing dated and 1.0.0 Git tags remain immutable audit records.

Future releases append to the committed ledger without renumbering historical entries, increment the revision and update the header, release metadata, manifest, acceptance and Git tag together. Full source rebuild coverage remains separately tracked.
