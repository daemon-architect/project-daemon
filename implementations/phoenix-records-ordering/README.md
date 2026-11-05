# Phoenix current work records

**R69.18, deployed November 5, 2026.** Two existing record views used incompatible source-order assumptions: Enterprise work reversed the document, while Security Improvements selected its first sections. A newly appended record could appear correctly in Enterprise work while the security summary still showed old work.

The current renderer selects retained `E` record IDs in descending numeric order for both views. Security Improvements shows the newest two records; Enterprise work retains search, ten-per-page pagination and expandable history. Source order no longer decides what is presented as latest. No record is deleted or rewritten by this renderer. Non-record summaries retain their existing fallback.

## Implementation and deployment

- [record_order.js](record_order.js): pure parsing/ordering and latest-summary functions, embedded in the existing bundle; no new request, polling, dependency or service.
- [patch.py](patch.py): exact R69.17→R69.18 source transformation, version/cache-key/history updates, with anchored source refusal.
- [install.py](install.py): default check-only, pinned existing two-asset overlay with checkpoint and no-change current-version recognition.
- [rollback.py](rollback.py): default check-only restoration of the two unchanged owned assets from the exact checkpoint.
- [verification.json](verification.json): native fixture and actual displayed-state acceptance.
- [SOURCE-MANIFEST.json](SOURCE-MANIFEST.json): reviewed implementation/source identities.

Use the current [clean-install payload](../phoenix-clean-install/README.md) for a new frontend. The overlay requires the existing Debian13/Python3.13 controller, its installed Node syntax checker and the exact accepted R69.17 assets. No package is installed and no Phoenix/application service is restarted by the overlay.

From this reviewed component on the controller:

```sh
sudo python3 -B install.py
sudo python3 -B install.py --apply
```

Unknown, mixed, unsafe or future assets stop. The protected checkpoint is `/var/backups/daemon/records-order-<timestamp>/`, containing two before-images and ownership/current hashes. A partial write must be resolved from that checkpoint; never force an unknown source through the patch. The source transformer applied to the normalized Git frontend produces exactly the deployed final hashes; no raw production source was exported.

For a fresh build use the linked frontend payload, not an overlay on an unknown version. Commission the existing Records API, enterprise document and Security Improvements source independently; this patch does not create project records or assume their content proves successful deployment. There are no secret values or site credentials in these inputs.

## Acceptance and rollback

The installed Node runtime checked six cases: nonchronological and numeric ordering, second/third-level record headings, a single record, missing records/fallback, large IDs and the two-record latest-summary limit. Actual desktop1440px/mobile390px checks require E329 in Enterprise work and Security Improvements, a verified merged Git link, R69.18, current trust/retry evidence, working native anomaly drilldowns, no overflow and no JavaScript errors. The existing684-test rebuild workflow remains required. This reversible presentation fix adds no test dependency or fixture to production.

Use the actual checkpoint printed by installation:

```sh
sudo python3 -B rollback.py /var/backups/daemon/records-order-<timestamp>
sudo python3 -B rollback.py /var/backups/daemon/records-order-<timestamp> --apply
```

Rollback verifies current and before-image hashes, restores only the two assets with original owner/mode and requires no restart. It refuses unknown successors. Refresh the browser and verify the earlier version; backend records, schedules, current integrity evidence, original AIDE findings and application state are unchanged. This frontend acceptance is separate from isolated full-environment reconstruction and sustained autonomy observation.
