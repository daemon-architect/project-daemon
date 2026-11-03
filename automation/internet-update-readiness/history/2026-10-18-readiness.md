# Historical deployment notes

This is the earlier implementation record, preserved for its original scope. Hold, release, kernel and reboot statements are dated historical observations. Follow the [current instructions](../README.md); do not reinstate obsolete migration holds from this page.

# Autonomous update readiness and Plex stable releases

> **Current overlay — 29 October 2026:** [Actual updated coordinator, kernel evidence, units, tests and deployment commands](../../../implementations/monitoring/collector-autonomy/README.md). Quarter-hour calendar checks continue independently of installation holds; short-lived permits still require recovery and maintenance acceptance. Current native evidence and Phoenix R69.5 supersede the deployment-time hold and missing-marker descriptions below. Historical examples are not instructions to restore obsolete holds.


> **Later activation acceptance:** Both remaining media guests passed coordinated reboot, service, mount and API checks. Phoenix shows zero confirmed pending reboots. Earlier pending-activation and torrent-check statements below are historical; future unattended execution remains separate. [Acceptance and limits](../../../implementations/media-activation/README.md).

> **Status reconciled 22 October 2026:** The deployment-time migration/recovery holds were resolved; core and three media security runs subsequently passed. All three media activations are accepted; future unattended-window acceptance remains outstanding. Historical startup failures below are not current universal holds. [Current delivery status](../../../docs/CURRENT-STATUS.md).

Deployed on 18 October 2026. Scheduled checks and permit enforcement are active; installation is intentionally held during the Arrakis encryption migration. This is not evidence that every Enterprise system is patched.

![Update readiness](../../../docs/screenshots/phoenix-update-readiness.png)

## Schedule, ownership and operator experience

CTRL runs `daemon-internet-update-control.timer` every 15 minutes (boot delay two minutes, jitter 30 seconds). [coordinator.py](../coordinator.py) reads existing update receipts, evaluates recovery evidence, and issues root-owned, machine-bound update permits expiring in 25 minutes. [guard.py](../guard.py) fails closed for absent, expired, invalid or writable-by-others permits and for a local maintenance marker.

The existing core rollout, media OS update timers, Seerr updater and CTRL live-TV updater now check the permit before execution. The existing core rollout covers its established Enterprise scope; this change does not silently enroll every inventory machine. Native Radarr, Sonarr and Prowlarr application updaters are not newly gated by this permit mechanism. Cerberus and RelayX remain manual-update only. Automatic reboot is not introduced.

Phoenix Operate and Records show [the panel](../panel.js): owner, gate reason, latest outcome, pending reboot, stale evidence, and CISA known-exploited vendor matches. A vendor match requires installed-version and exposure analysis; it is not proof of an affected host. The coordinator caches the official feed daily and sends a local `EnterpriseUpdateReadiness` warning through MON's existing Alertmanager. Email is not enabled by this work.

## Plex pipeline

[plex_update.py](../plex_update.py) checks the official public Linux feed every six hours, at 00/06/12/18:20 plus up to ten minutes jitter. It compares the running server identity with the stable release. A major-version change holds for compatibility review.

For an actual update it requires a valid permit, zero authenticated playback sessions, at least 5 GiB root headroom, an active service, no package transaction, the configured official HTTPS repository with signature checks, exact RPM name/version/architecture, a valid signature, ClamAV with fresh definitions and a clean scan. Permit and sessions are rechecked immediately before installation. Local preferences are preserved in a protected checkpoint. Running version and authenticated API health must pass afterward. Secrets remain in the protected host files and memory; they are not emitted in status.

No silent downgrade or automatic VM restore is performed after failure. A failed health check remains a failure with protected logs and the retained recovery copy available for deliberate recovery. The live upgrade branch has **not** been exercised: the installed release already matched the then-current stable version during that historical acceptance.

## Recovery gate and current stop conditions

The core gate requires the exact expected recovery VM set, matching source/latest set, verified replica status, and source completion within 48 hours. Media checks require recent completed backup evidence, an archive file and matching successful backup log. Media checks are not full isolated restore tests.

At deployment the core replica gate failed and recent media backup checks were unsatisfied. Existing backup files were present; this does not mean there were no backups. Three media OS receipts report pending reboots. These are explicit remaining acceptance requirements. A full current WAN exposure audit was not completed by this change.

`/etc/daemon/internet-update-policy.json` currently has `maintenance_hold=true`. After migration completion, verify storage mounts, application health, recovery copies, dependencies and playback before clearing that hold once. Automatic migration-completion detection is **not** implemented. Normal permitted cycles thereafter require no assistant invocation. Do not disable the recovery check to accelerate updates.

## Installed files and rebuild contract

| Source | Destination / owner |
|---|---|
| guard.py | `/usr/local/sbin/daemon-update-permit` on CTRL and the three media hosts |
| coordinator.py | `/usr/local/sbin/daemon-internet-update-control` on CTRL |
| plex_update.py | `/usr/local/sbin/daemon-plex-stable-update` on Plex |
| panel.js | Existing Phoenix frontend integration fragment |

Scripts are root-owned mode 0700. Policy and permits are mode 0600. The private policy contains `maintenance_hold`, `forge_address`, `monitor_address` and a `hosts` array with `name`, `role`, `address`, optional `vmid`, `units` and `receipts`. Use verified inventory and pinned SSH identities; no credentials belong in exported examples. This coordinator contains deployment-specific VM IDs and storage names, which must be reconciled before reuse elsewhere.

On gated services, `/etc/systemd/system/<service>.d/50-daemon-update-permit.conf` contains:

```ini
[Service]
ExecCondition=/usr/local/sbin/daemon-update-permit
```

The coordinator oneshot runs `/usr/bin/python3 /usr/local/sbin/daemon-internet-update-control`, with a five-minute timeout, umask 0077 and Nice 10. Plex's oneshot runs `/usr/bin/python3 /usr/local/sbin/daemon-plex-stable-update`, timeout 45 minutes, umask 0077, Nice 10 and idle IO scheduling. Its persistent timer uses `OnCalendar=*-*-* 00,06,12,18:20:00` and `RandomizedDelaySec=10min`.

Read-only operating checks:

```sh
# CTRL
systemctl status daemon-internet-update-control.timer --no-pager
systemctl show daemon-internet-update-control.service -p Result -p ExecMainStatus
# Plex
systemctl status daemon-plex-stable-update.timer --no-pager
systemctl show daemon-plex-stable-update.service -p Result -p ExecMainStatus
# Offline policy tests from this directory
python3 -m unittest discover -s . -p test_policy.py
```

Expected: scheduled timers, recent receipts and honest held/ready/attention states. Never treat a held permit or pending reboot as successful patch activation. UI evidence expires after 30 minutes. Seven offline tests cover permits, version parsing and exact/fresh recovery sets. The live current-release check and browser panel passed; actual package installation and rollback remain untested.

Rollback preserves the maintenance gate first. Disable the new Plex timer and coordinator timer, retaining denied permits and local maintenance markers while examining checkpoints under `/var/lib/daemon/internet-updates-checkpoints/`. Restore prior files and systemd drop-ins only under an explicit maintenance plan; removing guards blindly would permit older unattended jobs to run. Preserve protected logs and preferences. This publication deliberately excludes credentials, raw private deployment files and whole frontend snapshots.


## Dedicated Updates workspace — 18 October 2026

The status panel was too difficult to discover inside Operate and Records. A permanent **Operate → Updates** sidebar entry and an Overview link now open `/#updates`. Schedule and result tables are expanded by default. Operators can see six enabled schedules across four owners, the exact managed systems, next runs with the host timezone, last results, available running versions, backup gate state and pending reboots. No raw configuration or credentials are exposed.

[Actual workspace screenshot](../../../docs/screenshots/phoenix-updates-workspace.png) · [UI source](../updates-workspace.js) · [Authenticated browser receipt](../../../evidence/2026-10-18-updates-workspace.json)

The existing authenticated improvements API supplies the page; no new listener, API restart or installation action was introduced. Add `updates` to the page map, Operate navigation group, render map and source dependency map; it depends only on `improvements`. The Overview summary uses the same cached source. `updatesView()` and `updateOverview()` are integration fragments for the existing frontend. Source failure or observations older than thirty minutes display unverified/stale status. The same existing timers continue running independently of browser sessions.

Live acceptance used the real Phoenix DNS URL and verified sidebar selection, Overview navigation, direct reload, all four owners and six schedules, mobile page overflow absent and zero JavaScript errors. A browser-only stale-response test verified loss of current status; live data was restored afterward. No patch transaction or reboot was triggered by the UI test.

Coverage: core rollout targets MON, LOG, Issuing CA, Phoenix/CTRL and Forge; media owners are Plex, Media Ops and Media Download. Other appliance stacks and native application updaters must not be inferred as covered by these six schedules. Cerberus and RelayX remain manual-update only. Migration and backup gates still hold installations, and pending reboots still require coordinated activation.

The deployed release is `updates-workspace-polish-1792375574759115538`. The retained `shared-storage-1792373004352306870` release is the pre-workspace rollback target. Repoint the existing frontend symlink atomically to a verified retained release if needed; do not remove update guards or change migration tasks as part of UI rollback.
