# Guarded Enterprise updates

**Current acceptance: 3 November 2026 UTC, Phoenix R69.12.** The obsolete Arrakis migration-only hold was released after sixteen current dependency checks. All four configured owners and their native permit guards passed. This restored eligibility for existing schedules; it did not force an installation or prove every package current. [Dated deployment and actual desktop/mobile evidence](verification-20261103.json).

## What runs without opening Phoenix

The controller observes recovery, update schedules, activation and results on quarter-hour calendar deadlines. Root-owned, machine-bound permits expire after 25 minutes. The consumer [guard](guard.py) denies missing, expired, malformed or unsafe permits and local maintenance markers. The configured scope is **MON, LOG, Issuing CA, CTRL and Forge**, plus **Plex, Media Ops and Media Download**. Other Enterprise inventory machines are not automatically enrolled. Native Radarr/Sonarr/Prowlarr application updates are separate. Cerberus and RelayX firmware remain manual; no automatic reboot is enabled.

Phoenix **Operate → Updates** (`/#updates`) displays owner and schedule, next run, backup eligibility, dated actual outcomes, current activation evidence and failures. Records **E306** explains this release and the remaining integrity review. Readiness is not installation or activation. Data older than thirty minutes becomes stale; unreachable observations are unavailable. Local Alertmanager delivery is used; email delivery is not claimed. Existing [functional checks](../../implementations/monitoring/functional-assurance/README.md) and [independent collector supervision](../../implementations/monitoring/collector-autonomy/README.md) check the producers independently of browser visits.

## Plex artifact safety

The [actual deployed worker](plex_update.py) retains official HTTPS repository, exact RPM identity and signature checks, definitions no older than 48 hours, current recovery permit, zero authenticated playback sessions, 5 GiB root headroom, major-version stop and post-install authenticated health checks. Its six-hour schedule uses the captured [native units](units/daemon-plex-stable-update.timer).

A package now needs an explicit complete clean scan of the **same protected file**. Limits, encryption alerts, skips, warnings, errors, timeout and a changed/replaced file stop installation. Files must be single-link regular files owned by the service user, without group/world write access, and at most 384 MiB. Hash and device/inode/size/timestamps are checked around the scan. ClamAV is limited to 2 GiB expanded data, 20,000 entries and recursion 32; reaching a limit is a rejection, not a clean result. These are bounded scanner checks, not a guarantee against every malicious package. [ClamAV's option contract](https://github.com/Cisco-Talos/clamav/blob/main/docs/man/clamscan.1.in) explains the limit-alert behavior.

The installed engine passed a benign-file smoke check. Fourteen negative/positive tests cover the safety decisions. No full update or Plex restart was forced for acceptance. The unmodified official-feed, download and install branches retain their earlier verification limits.

## Current source and dependencies

| Input | Runtime location / purpose |
|---|---|
| [coordinator.py](coordinator.py) | `/usr/local/sbin/daemon-internet-update-control`; current materialized producer, exact deployed hash in the source index. |
| [update_hold_policy.py](update_hold_policy.py) | `/usr/local/lib/daemon/update_hold_policy.py`; installation-hold semantics. |
| [guard.py](guard.py) | `/usr/local/sbin/daemon-update-permit` on CTRL and the three media hosts. |
| [plex_update.py](plex_update.py) | `/usr/local/sbin/daemon-plex-stable-update` on Plex. |
| [units/](units/daemon-internet-update-control.service) | Exact collected service/timer fragments and the effective quarter-hour schedule override. |
| [policy.example.json](policy.example.json) | Private `/etc/daemon/internet-update-policy.json` schema. Replace placeholders locally; bootstrap remains held. |
| [hold release](release_verified_migration_hold.py) and [policy](hold_release_policy.py) | One-time, exact legacy migration hold reconciliation; unrelated/manual holds are refused. |
| [source index](SOURCE-MANIFEST.json) | Native destinations, source hashes, external prerequisites and acceptance limits. |

The current coordinator reconstructs exactly from the [published base](../../implementations/monitoring/collector-autonomy/source/update_control.py) plus the [activation-notice patch](../../implementations/monitoring/auxiliary-library-activation/source/patch_readiness.py). CI proves equality; do not apply that historical patch a second time to the materialized source. The base remains intact for existing staged installers.

Additional runtime helpers must already be installed: [core evidence](../../implementations/core-activation-evidence/README.md), [runtime-library observer and probe](../../implementations/enterprise-library-activation/RUNBOOK.md), [activation notice](../../implementations/monitoring/auxiliary-library-activation/README.md), and [current reboot status](../../implementations/monitoring/collector-autonomy/README.md). Follow their manifests and dependency order; older exact-owner patchers refuse successor versions. Do not overwrite a newer controller with historical source. [Rebuild and operations](RUNBOOK.md) gives exact commands and stop/rollback conditions.

## Legacy hold acceptance and remaining work

The [release policy](hold_release_policy.py) requires the exact documented migration reason, Boolean hold and all sixteen gates, with no unknown/missing proof. It checks encrypted production/unlock/health and scheduled recovery; accepted boot/kernel/guest cohort; core replica and recent completed media backup metadata; independent guardian, critical dependencies, workflows and 39 functional checks; no other installation overrides; unchanged scope; and the exact strict Plex worker. Protected original policy and native receipt are retained. A repeated command observes that same release; concurrent policy changes stop it.

Media archive existence, age and completed logs are **not isolated restore proof**. The release does not automate future migration acceptance. Normal permits continue expiring and reevaluating backup gates. Three original AIDE drift findings remain under analysis: current attribution reports zero other installed-RPM content differences and zero reported metadata risks, while unowned files, configuration provenance and native updater removals remain unresolved. Original baselines and previous derived receipts were preserved; no new complete integrity scan or malware-free certification is claimed.

Security Onion vendor maintenance still needs its specific authorization; switch package-update authority remains insufficient. Complete clean-environment reconstruction and sustained unattended acceptance remain in progress. [Historical deployment notes](history/2026-10-18-readiness.md) preserve older hold/reboot descriptions without presenting them as current instructions.
