# Phoenix R57 — bandwidth activity evidence

Deployed 2026-10-20. The Overview panel beneath Bandwidth consumption explains high-usage intervals using read-only application history. Open an event for a modal timeline without losing page position. Summary indicators also open evidence. No model inference, packet capture, traffic blocking, speed test, download or service operation is triggered by viewing this panel.

## Operator behavior

- A systemd timer on the controller collects once per minute, independently of Phoenix users or an assistant session.
- Threshold: 300 Mbps download OR upload averaged over an observed interval of at least 30 seconds. Current WAN observations are approximately one minute, not instantaneous peaks. This intentionally reuses the existing router collector rather than adding frequent full-router queries.
- Consecutive high intervals are grouped. Keep at most 100 events for seven days. At most 200 history rows per application from the preceding 48 hours are examined per poll.
- A verified media workflow requires the same SHA-256 of the downloader job identifier in SABnzbd and Radarr/Sonarr history. A matching completed job overlapping the high interval yields **Likely media download**, not proof that it explains every WAN byte.
- Radarr requests are linked through the catalog identifier to Seerr request records. Automatic request origin is supported by the deployed Seerr watchlist implementation. Human identity and content names are intentionally absent.
- A recorded import is distinguished from Plex indexing and playback; neither is inferred from an import.
- Unexplained spikes remain visible and counted for 24 hours. The panel never equates unexplained with malicious.
- Missing feeds show partial/unavailable evidence. Failed retrieval does not erase a previously established event. Collector freshness and original WAN observation times are separate.

## Components and trust boundaries

| File | Purpose / target |
|---|---|
| `probe.py` | Read-only media host and downloader probes; `/usr/local/lib/daemon-bandwidth-probe.py`, root-readable |
| `activity.py` | Controller correlator, `/opt/daemon/phoenix/execution/bandwidth_activity.py` |
| `view.js`, `style.css` | UI functions and scoped styling added to the existing Phoenix frontend |
| `deploy.py` | Guarded integration with local baseline hashes, source syntax checks, server rollback and trusted HTTPS asset verification |
| `release.py` | R56 → R57 release metadata and fingerprints |
| `test_activity.py` | Six algorithm acceptance tests |
| `browser-verification.json` | Authenticated deployed-browser acceptance receipt |

Existing controller SSH access is used; no keys or new login authorization are installed. The probe never serializes configuration, URLs, account identities, titles, media paths or API keys. It uses the existing local SABnzbd API key in memory and selects explicit database columns. Controller cache is root-owned, mode 0640, readable by the existing Phoenix API group. Authenticated API: `GET /api/v1/bandwidth/activity`. Browser reads cached data, never synchronously queries media hosts.

This release does not provide exact per-client flow accounting. Other devices, backups, updates, torrents and non-media transfers are not automatically attributed. Queue rates are live observations; historical matches require completion records. Sonarr history is supported, but Seerr origin tracing currently covers Radarr movies only. Missing application history can prevent attribution. These limits are rendered in the dashboard.

## Installation / rebuild inputs

Prerequisites: existing Phoenix deployment with `bandwidth.py`, WAN history, authenticated API and frontend; Python 3 and systemd on controller; existing pinned SSH access to media hosts; existing SABnzbd virtual environment with configobj; SQLite databases at paths in probe.py; Node available for syntax checking. No dependencies are installed automatically.

On the operations host, `deploy.py` uses the established `tls_logging.host` transport. Before running, obtain current deployed files from `/opt/daemon/phoenix-next/web/{command.js,command.css,api.js,index.html}` and `/opt/daemon/phoenix/api/server.py` into local `before-*` files. Keep those full operational files local; they are not part of this publication. Review integration anchors and expected source hashes against the intended baseline. Adjust inventory addresses and paths for a different environment; do not run an unedited site-specific installer elsewhere.

```sh
python3 -m unittest -v test_activity.py
python3 deploy.py
# For the intended R56 baseline only, after deployment acceptance:
python3 release.py
```

`deploy.py` installs `/etc/daemon/bandwidth-activity.json` with downloader/media addresses and `threshold_bps`. It creates `daemon-bandwidth-activity.service` and `.timer`. Service timeout is 35 seconds; SSH probes run concurrently with individual 12-second timeouts. Hardening: NoNewPrivileges, PrivateTmp, ProtectSystem=strict, ProtectHome=read-only and one writable state directory. Rerunning against changed production sources stops rather than overwriting them.

The original collector remains the WAN source. Do not shorten sampling by simply changing this timer: that would reuse the same WAN observation and would not create higher-resolution evidence.

## Operations and acceptance

Run on controller:

```sh
systemctl status daemon-bandwidth-activity.timer
systemctl show daemon-bandwidth-activity.service -p Result -p ExecMainStatus
systemctl list-timers daemon-bandwidth-activity.timer
# Read-only scheduled collection; no traffic generation:
systemctl start daemon-bandwidth-activity.service
```

Expected: timer active, service Result=success, fresh cache, download/media sources available, Radarr/Sonarr coverage true. A oneshot service is normally inactive between timer runs. Inspect the authenticated Overview panel for health and evidence; raw production state is not an export artifact.

Live acceptance matched an actual completed 22.66 GB download through an automatic Seerr request, Radarr RSS grab and import receipt. Browser acceptance covered authenticated display, timeline, Escape/backdrop close, mobile width, no JavaScript errors and unavailable-source behavior. Screenshots are cropped to this feature, with content titles and identities omitted. No new download was initiated for testing.

## Failure and rollback

Stop if a source hash differs, a probe is unavailable, syntax fails or trusted HTTPS verification fails. The installer keeps the previous UI release and server source under `/var/lib/daemon/bandwidth-activity-checkpoints/<timestamp>/`. The first deployment readiness failure restored the prior UI/server; the final deployment uses bounded readiness retries.

To roll back, on controller disable the timer, restore the checkpoint's server.py to `/opt/daemon/phoenix/api/server.py`, atomically repoint `/opt/daemon/phoenix-next/web` to the checkpoint's previous-web directory, and restart only `phoenix-api.service`. If R57 metadata was applied, restore `release-R57/release.json` to `/opt/daemon/state/phoenix/reminders/release.json` preserving original owner/mode. Verify authenticated access and the prior version. Do not reboot appliances or media guests. Read-only probe files can remain inert or be removed after the timer is disabled.

Git publishes only the reviewed feature implementation, tests, this guide and a non-sensitive acceptance receipt. Runtime data, credentials and unrelated operational source are excluded.

## Publication boundary

Screenshots, live release manifests and runtime records remain inside the lab. This source-only package replaces infrastructure addresses with DOWNLOAD_HOST_ADDRESS, MEDIA_HOST_ADDRESS and PHOENIX_HOST_ADDRESS; populate them locally before installation. Host display labels are generalized. Browser acceptance was performed on the real deployment before this outbound sanitization.
