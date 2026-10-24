# Phoenix R66 scanner interface and evidence dialog

This is the actual deployed `/opt/daemon/phoenix-tools/index.html`, recovered and improved on 2026-10-24. It completes the scanner frontend source alongside the [backend, workers and maintenance bundle](../phoenix-scanner-recovery/README.md). It is not the entire Phoenix command-center frontend.

## Operator workflow

Open `/tools/` through the authenticated Phoenix deployment. Choose an environment and eligible machines, a registered service, an approved artifact, one device or registered network members. The picker maintains a draft selection, caps selection at 64, filters by name/address and shows unavailable systems. More intensive profiles require one machine; fixed vulnerability checks prompt before submission. The browser submits only the selected identifiers/profile; backend inventory and policy remain authoritative.

Catalogue/history refresh every five seconds without rebuilding selections. The maintenance details section holds its displayed content while open. The page shows execution history, recorded commands, stop requests, exposure changes and bounded related evidence. Historic receipts without recorded argv are explicitly labeled. Result downloads are internal evidence and require independent sanitization before leaving the lab; the browser does not guarantee sanitized exports.

## R66 change

Previously `detail()` rendered evidence into a section below the page. It now opens a native modal dialog at the current viewport with an accessible heading, Close button, Escape dismissal and outside-click dismissal. Existing selection values remain intact. The existing result renderers, JSON download, exact-command escaping and scan authorization are preserved. No scan is started by opening or closing evidence.

The implementation uses native DOM, fetch and dialog APIs; no frontend build system, new package or external script is added. The existing API serves the HTML per request with no-store. Deployment needed no API, worker or Plex restart. Release metadata was promoted from R65 to R66 with rollback copies.

## Request and data dependencies

| Interaction | Endpoint |
|---|---|
| Catalogue, maintenance, history | GET `/api/v1/tools` |
| Selected evidence | GET `/api/v1/tools/results/{id}` |
| Explicit inspection submission | POST `/api/v1/tools/run` |
| Explicit stop request | POST `/api/v1/tools/cancel` |

POST uses the existing operation header. The browser code relies on the server's authenticated access boundary; UI-disabled controls are not security enforcement. HTTP errors appear as operator messages. Data schemas and exact target bounds are described in the backend bundle.

The standalone scanner page's fetch helper has no explicit client-side deadline or abort controller; a stalled fetch can wait on browser/network timeout. Poll requests are not explicitly serialized. These remain implementation limitations, not new guarantees from the dialog change. Main Phoenix API-client behavior must not be assumed to apply to this separate page.

## Rebuild / deploy / rollback

Prerequisites: existing authenticated Phoenix API, the matching tools backend/catalogue/worker, allowed target policy, browser support for native dialogs and the existing runtime dependencies. No scan engine is downloaded by installing this HTML.

1. Checkpoint `/opt/daemon/phoenix-tools/index.html` and current release metadata/web symlink.
2. Verify the previous UI hash matches the expected version before replacement. The prior recovered R65 scanner HTML hash was `487695ee798808817216b80e997d43426e5cc8a36c21e613b84d3431330bc01e`.
3. Install this file to `/opt/daemon/phoenix-tools/index.html` retaining existing owner/mode. Coordinate release metadata with the main Phoenix release process.
4. Open `/tools/` after authenticating. Inspect an existing result; verify dialog fit, dismissal and selection retention. Do not run a scan solely to get evidence for this check.
5. Restore the checkpointed HTML and prior metadata/web symlink if acceptance fails. A service restart is unnecessary for this static per-request route.

```sh
# Existing Playwright and Chromium runtime required; no browser installation occurs here.
BROWSER_EXECUTABLE=/path/to/chromium python3 test_ui.py
```

Fourteen offline checks pass using synthetic data and stubbed routes, covering empty/selected scope, modal semantics, escaped commands, Escape/Close/backdrop dismissal, selection preservation, refresh, mobile fit and zero operation requests. The fixture address is documentation-only. Live existing-history acceptance confirmed modal rendering, Escape/Close, mobile fit, zero JavaScript errors and zero submitted operations; see `live-verification.json`. Live browser verification used an HTTPS trust exception, so it does not prove client CA installation.

The backend bundle now has its actual UI source available. Reviewed engine acquisition/provenance inputs, complete remaining Phoenix modules/configuration and isolated whole-environment rebuild acceptance remain separate dependencies. No full rebuild completion is claimed.
