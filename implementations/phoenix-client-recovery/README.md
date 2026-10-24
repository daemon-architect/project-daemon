# Phoenix browser API client — recovered implementation

`api.js` is the reviewed deployed native JavaScript module from `/opt/daemon/phoenix-next/web/api.js`, collected 2026-10-24. It is imported by the command frontend; query-string release labels are cache keys, not a separate application version. No bundler is required for this module. The complete Phoenix installer and feature dispatch remain under recovery.

The endpoint map names actual UI consumers. `request()` uses same-origin credentials, a fifteen-second owned deadline, explicit session-expiry handling, bounded operator errors for approved mutation routes, and understandable connection/trust errors. Providing a caller signal transfers responsibility for the deadline to the caller. The helper does not itself authorize mutations; the server and brokers remain enforcement points.

`freshness()` accepts seconds, milliseconds and parseable dates, defaults to ten minutes, respects explicit unavailable/stale flags, and clamps future timestamps to zero age. That last behavior can hide clock skew and is a known limitation, not a claim of perfect freshness. `safeURL()` rejects script and protocol-relative URLs but accepts HTTP as well as HTTPS; it is not a TLS enforcement mechanism.

Seventeen offline browser checks passed; see `offline-tests.json`. The harness blocks network access and stubs fetch. With an already installed Playwright/Chromium runtime:

```sh
BROWSER_EXECUTABLE=/path/to/chromium python3 test_client.py
```

No browser download, production request or production modification is performed by this test. The check establishes module behavior, not full UI or clean-install acceptance. Deploy only as part of a checkpointed Phoenix web release; rollback switches the web symlink to its previous release. Do not replace the deployed module solely to run these tests.
