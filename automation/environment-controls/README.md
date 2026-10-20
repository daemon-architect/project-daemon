# Phoenix R53 — Environment controls

Environment controls now groups existing capabilities into four selectable views:

- **Attention:** persistent failed/stale indicators, the existing Enterprise update summary and dependency-based diagnosis cards.
- **Traffic paths:** compact path results, last-check ages, expected check times where the schedule is established, local evidence dialogs, performance signals and monitoring coverage.
- **Systems & recovery:** dependency inspection, paginated inventory, recovery readiness and links to existing guarded operations.
- **Activity:** session state-change notifications and existing operation/audit history.

The timing strip separates receipt of page data (existing 15-second polling while visible) from the environment collector timestamp and nominal collection interval. Path results retain source-specific expiry: boundary probes use 1,100 seconds, management listeners 180 seconds and Proton 45 seconds. Boundary checks are expected every 15 minutes; absent schedule metadata elsewhere is explicitly identified rather than invented. An overdue expected check does not automatically mean failed connectivity.

## Notifications and interaction

Initial observations seed a baseline without creating notification noise. Changes of status create a bounded, memory-only history of twelve entries for the selected scope. Repeated equal states are deduplicated. Failed or stale items retain a visible banner. A disappeared incident reads “No longer reported,” not confirmed recovery. The history is local to the open page session; it is not a new persistent alerting or delivery service. Existing durable action records remain available under Activity.

Tab changes hide/show existing sections without rerendering their controls. Polls update timing, path result cells and notices in place. Evidence dialogs remain open across polls and explicitly show a snapshot at opening; close/reopen for newer evidence. Escape, the close button and clicking the backdrop dismiss the dialog. Existing scope selectors, dependency controls, guarded operations, authorization and confirmation requirements remain in force. No operational actions run from these new presentation controls.

## Implementation and rebuild

`controls.js` contains the section organizer, presentation state, evidence dialog, timing and notification logic. `controls.css` supplies dark-theme layout, readable typography and responsive navigation. `build.py` applies the changes to local R52 `environment.js.before`, `environment.css.before`, `command.js.before` and `index.html.before` inputs. Raw deployed snapshots remain local and are not published. It includes the prior intelligence and coverage renderers and reorganizes their output; it does not replace collectors or introduce network calls.

`deploy.py` requires the private operations transport and passing preview acceptance. It verifies original source hashes, creates immutable R53 assets, preserves previous release metadata and symlink target, and publishes the new manifest. No service restart is required. The local deployment receipt identifies the rollback checkpoint: restore its release metadata and previous frontend symlink target, retaining R53 manifests as historical evidence.

## Verification and limits

Preview and live browser receipts cover all four views, separate timers, a dialog surviving the normal refresh interval, keyboard dismissal, retained inventory controls, notification deduplication/failure/transition cases, and mobile page overflow. Controlled state transitions are browser-only fixtures and not network test results. The live screenshot is sanitized and visually reviewed. Existing failed or untested checks remain visible; this UI work does not remediate those underlying systems or prove complete security coverage. Browser tests use the established internal endpoint and do not constitute a certificate-trust audit.
