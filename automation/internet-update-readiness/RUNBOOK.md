# Rebuild, operate and recover the update guard

## Prerequisites and order

Target the existing Debian controller and Rocky Linux 10.2 x86_64 Plex guest. Python 3.11+ is required (`hashlib.file_digest`); the recorded media runtime is Python 3.12. Plex needs native DNF/RPM, its signed official repository and installed ClamAV supporting every option in `scan_update_artifact`. A missing scanner/database or unsupported option closes the gate. This component does not install those packages, credentials, base hosts, backup providers or Phoenix from scratch.

1. Reconstruct protected management SSH identities and verified host keys, inventory, encrypted storage and actual service mounts. Use [the platform inventory](../../docs/inventory/README.md) and [controller clean-install inputs](../../implementations/phoenix-clean-install/README.md).
2. Reconstruct existing core/media scheduled update workers, current completed recovery backups and local maintenance policy. Validate real archive/log evidence; do not fabricate it.
3. Install the coordinator helpers listed in the [README](README.md), including `runtime_probe.py` → `/usr/local/libexec/daemon-library-activation-probe.py` and `runtime_observer.py` → `/usr/local/libexec/daemon_library_observer.py` from `implementations/enterprise-library-activation`. Its runbook identifies upstream passive-assessor inventory dependencies. Install `activation_notice.py` → `/usr/local/libexec/daemon_activation_notice.py`, `core_reboot_evidence.py` → `/usr/local/libexec/daemon_core_reboot_evidence.py` and the current reboot helper through their published procedures. Preserve package modes and verified native target bindings.
4. Use the **current materialized coordinator**, not an older bootstrap owner. Configure local values in `policy.example.json`, initially held. All source hashes must match `SOURCE-MANIFEST.json`. Keep the policy root-owned mode 0600; SSH secrets remain separately provisioned. The root role's empty address means local controller execution; other addresses are placeholders to replace locally.
5. Integrate the existing authenticated Phoenix Updates/Records consumers. The fragments `panel.js` and `updates-workspace.js` are historical integration references, not a current complete frontend. Follow [the current Phoenix source build](../../implementations/phoenix-clean-install/README.md); no new public listener is needed.

## Install current source on a newly reconstructed owner

These commands run from this component directory on the named target, after the dependencies above. For an existing production owner, compare/checkpoint it first and stop for unreviewed source or running transactions. Do not run the fresh-owner commands blindly over a successor.

```sh
# CTRL, fresh reconstructed owner only; retain the bootstrap hold.
sudo install -d -m 0755 /usr/local/lib/daemon
sudo install -m 0644 update_hold_policy.py /usr/local/lib/daemon/update_hold_policy.py
sudo install -m 0700 coordinator.py /usr/local/sbin/daemon-internet-update-control
sudo install -m 0700 guard.py /usr/local/sbin/daemon-update-permit
sudo install -m 0644 units/daemon-internet-update-control.service /etc/systemd/system/
sudo install -m 0644 units/daemon-internet-update-control.timer /etc/systemd/system/
sudo install -d -m 0755 /etc/systemd/system/daemon-internet-update-control.timer.d
sudo install -m 0644 units/daemon-internet-update-control.timer.d/95-readiness-calendar.conf /etc/systemd/system/daemon-internet-update-control.timer.d/
# Provision the completed private policy separately; never echo it into logs.
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-internet-update-control.timer
sudo systemctl start --no-block daemon-internet-update-control.service

# Plex, fresh reconstructed owner only; do not invoke updater main for a smoke test.
sudo install -m 0700 guard.py /usr/local/sbin/daemon-update-permit
sudo install -m 0700 plex_update.py /usr/local/sbin/daemon-plex-stable-update
sudo install -m 0644 units/daemon-plex-stable-update.service /etc/systemd/system/
sudo install -m 0644 units/daemon-plex-stable-update.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-plex-stable-update.timer
```

The captured timer base is intentionally overridden by `95-readiness-calendar.conf`; forgetting that directory would restore the obsolete relative schedule. Existing gated update services use a native drop-in:

```ini
[Service]
ExecCondition=/usr/local/sbin/daemon-update-permit
```

Install it only for the reviewed existing core/media/Seerr/live-TV units from the site policy. It does not enroll additional services automatically.

## Existing Plex scan upgrade

The [installer](install_plex_scan_gate.py) accepts only the known previous worker or this exact current worker. It uses the worker's own lock, refuses an active worker, retains a root-only checkpoint, replaces source atomically and restores the original timer state. It does not invoke updater main, download a package or restart Plex. This wrapper was added after the original equivalent atomic deployment; only its already-installed `--check` path has production acceptance.

```sh
# Run on Plex from the complete reviewed component directory.
sudo python3 -B install_plex_scan_gate.py --check
sudo python3 -B install_plex_scan_gate.py
sudo systemctl show daemon-plex-stable-update.timer -p ActiveState -p NextElapseUSecRealtime
sudo sha256sum /usr/local/sbin/daemon-plex-stable-update
```

Expected worker hash: `00eeea8f6c2328ea00eb16e3715f9f950481a7de259115a8ca978417eb8733e1`. Unknown source, held/missing permit, recent backup failure, scanner rejection, active playback or unavailable health stops installation. Preserve the protected worker receipt; do not hide a failure or weaken the gates.

## Reconcile only the accepted legacy migration hold

This command is deliberately bound to the accepted Project DAEMON layout and exact worker versions; it is not a generic automatic hold-clearer. The site plan references key **paths**, never embedded keys. Copy `site-plan.example.json` locally, replace placeholders, set mode 0600, and supply the reviewed [transport](../../implementations/maintenance/environment-update-restart/transport.py), protected against group/world writes. Controller ID, host cohort and backup IDs must match the code; otherwise stop and review rather than rewriting gates to manufacture success.

```sh
# On the authorized operations workstation, from this repository root.
chmod 600 /absolute/private/update-site-plan.json
python3 -B automation/internet-update-readiness/release_verified_migration_hold.py   --site-plan /absolute/private/update-site-plan.json   --transport-source implementations/maintenance/environment-update-restart/transport.py
```

Expected first result: `legacy_migration_hold_released` and all sixteen gates true; only `maintenance_hold` and `maintenance_reason` change. Existing readiness observation then refreshes permits, without forcing update jobs. Repeated execution returns `already_released` only if the native receipt still matches the current private policy hash. A different/manual/bootstrap hold must be handled by its own acceptance plan; this helper refuses it.

## Verification and operations

```sh
# Repository root: offline safety and source-consistency tests.
python3 -B -m unittest discover -s automation/internet-update-readiness -p 'test_*.py' -v
python3 -B tests/verify_documentation.py
python3 -B tests/verify_system_documentation.py
python3 -B tests/verify_rebuild_manifests.py
# CTRL, local readonly checks; do not export complete runtime records.
sudo systemctl show daemon-internet-update-control.service -p Result -p ExecMainStatus
sudo systemctl show daemon-internet-update-control.timer -p ActiveState -p NextElapseUSecRealtime
sudo /usr/local/sbin/daemon-update-permit
```

Verify the three media native guards locally too. In Phoenix `/#updates`, require four owners, current evidence, real next deadlines and explicit held/ready/attention outcomes. Check actual latest installation receipts and per-host activation separately. `ready` does not mean installed/latest. For this dated deployment, Updates/Records E306 passed at widths 1440 and 390 without horizontal overflow or JavaScript errors. This is browser-function acceptance, not a new TLS audit; trusted TLS was separately established by the accepted postboot checks.

## Rollback and stop conditions

If scan deployment fails, preserve the hold and logs. The installer restores its exact prior worker only when its own candidate is still present; a concurrent source change stops rollback for review. Restore a checkpoint deliberately under the updater lock with its timer paused and the service inactive; restoring older scan behavior reduces protection and must not be treated as a permanent remediation. Return the timer to its captured prior state.

If hold-release acceptance fails, the helper does not modify policy. The normal coordinator continues evaluating its configured recovery and maintenance gates and denies/lets permits expire when those gates fail. Broader storage/service health is independently supervised; not every observation in the one-time release preflight is a continuous permit condition. To reinstate a deliberate hold, use the existing local policy workflow under `/var/lib/daemon/internet-updates/lock`, preserving a protected checkpoint and a clear new reason; refresh observation to distribute denials. Do not restore a whole old policy over subsequent unrelated changes. Removing the permit guard or timers is not a safe rollback.

Retain original integrity baselines and dated reports during provenance review. The refreshed attribution is not permission to accept all drift. Whole-environment fresh reconstruction and prolonged unattended operation remain separate unfinished acceptance gates.
