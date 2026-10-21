# Phoenix R58: storage retention and recovery visibility

Deployed and browser-verified on 2026-10-21. The Storage workspace distinguishes live backup allocation, snapshot-held blocks, encrypted dataset quota headroom and overall pool capacity. It replaces an obsolete unencrypted-storage statement with measured encryption/key availability and original-filesystem retirement evidence.

## Implementation and dependencies

- `probe.py`: read-only TrueNAS middleware and ZFS probe, installed on Arrakis at `/var/lib/daemon/storage-retention/probe.py`. Requires the existing TrueNAS Python client, ZFS, and local access to the retirement receipt. Reads only the encrypted production root and backup dataset.
- `monitor.py`: existing controller collector, at `/opt/daemon/phoenix/execution/arrakis_monitor.py`, extended to invoke the probe in its existing SSH session. Replace `NAS_MANAGEMENT_ADDRESS` with the private NAS address. Preserve established SSH identity and host-key verification. Cached output remains `/opt/daemon/state/phoenix/arrakis-current.json`; its existing timer and authenticated API route `/api/v1/arrakis` remain in use.
- `view.js`: the rendering function integrated into `storageView` in the deployed command bundle. Uses existing `freshness`, `bytes`, `stat`, `status`, `esc` and `clock` UI helpers. This is a component, not a standalone application.
- `browser-verification.json`: actual authenticated desktop/mobile and stale-data acceptance results. No runtime content records or images are included.

Both collector and retention evidence must be no older than 180 seconds. Missing or stale evidence displays Not observed. Pool capacity and quota headroom are separate limits; snapshot-held allocation is not a deletion recommendation. Opening the page cannot execute cleanup.

## Rebuild and acceptance

1. Install `probe.py` on the NAS at the path above using the existing authorized deployment mechanism; keep owner root and non-world-writable permissions. Run `python3 /var/lib/daemon/storage-retention/probe.py` locally; expect a RETENTION_JSON record with available true. Treat errors as unavailable evidence, not healthy storage.
2. Back up the controller collector, substitute the NAS placeholder, and install the collector at its established path. Preserve existing owner/mode. Run `python3 /opt/daemon/phoenix/execution/arrakis_monitor.py`; inspect the cache for current retention evidence. Do not publish its raw contents.
3. Add `storageRetentionView` to the existing Phoenix command bundle and call it from Storage using the authenticated Arrakis response. Replace the former static encryption statement. Check JavaScript syntax and publish through the existing immutable-release symlink mechanism.
4. Verify authenticated desktop/mobile rendering, fresh encryption/retirement/source-policy fields, stale evidence refusal, unauthenticated API denial, and zero browser JavaScript errors.

The deployed release is R58. The previous R57 web release remains available. Controller rollback files are `/var/lib/daemon/storage-retention-R58/arrakis_monitor.py`, `previous-web`, and `release.json`. Restore the collector and web symlink/metadata together if acceptance fails; the NAS probe is read-only and can remain unused. No service restart or storage policy change is required for this UI capability.

## Limits and follow-up

Source snapshot retention was observed as 30 days. Destination recovery tasks were still configured with no expiry at this release. Automatic destination retention remains separate work: the historical metadata verifier must first become compatible with rolling snapshot expiry. This release does not claim that change is complete or that every recovery copy has passed a full application restore.
