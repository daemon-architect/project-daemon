# Unattended workflow observation

Deployed and checked October 26, 2026 UTC. This extends the existing Phoenix coverage view and MON metrics; it is not an autonomous repair engine or proof that the lab can already operate unattended for seven days.

## Why this exists

Fresh dashboard collectors concealed failed underlying scheduled jobs. The observer inspects registered Enterprise Linux timers, required services and failed service units independently of browser sessions. It preserves security findings instead of making the dashboard green by accepting new integrity baselines.

The first live inventory contains 13 hosts, 238 enabled schedules and 26 required services. Twelve hosts returned inspection data; Wazuh's guest-execution transport is deliberately disabled. At initial deployment Wazuh was unknown for this additional inspection. The restricted transport described below has since resolved that gap. Existing Wazuh service monitoring is separate.

## Source and dependencies

| File | Target / purpose |
|---|---|
| automation_probe.py | Host-side read-only systemd inspection; returns states, not logs or environment variables |
| autonomy_observer.py | Controller orchestration, bounded parallel collection, atomic receipt and eight-day aggregate history |
| daemon-autonomy-observer.service / .timer | Controller execution budget and five-minute completion-based schedule |
| targets.example.json | Private inventory schema; replace placeholders locally; never publish real access configuration |
| autonomy-panel.js | Deployed Phoenix panel function; depends on existing escaping, status and clock helpers |
| watchdog.patch | Existing freshness supervisor integration; fresh findings do not trigger repeated recovery |
| metrics.patch | Existing monitoring exporter source allowlist integration |
| readiness.py | Bounded listener acceptance helper used by certificate renewal |
| test_*.py | Schedule, integrity, observation-window and readiness regression checks |

Dependencies: Python 3, Linux systemd, established pinned SSH trust and authorized access. Optional Proxmox guest-exec transport requires an already-authorized enabled guest agent. Do not enable guest execution just to turn an unknown result green. Appliance and application acceptance require their own collectors.

## Rebuild the observer

On an authorized controller, review these files and the installed versions before executing. Do not replace an existing inventory with the example. Record a root-readable checkpoint of every existing destination first.

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'
sudo install -d -m 0755 /usr/local/lib/daemon /etc/daemon
sudo install -d -m 0700 /var/lib/daemon/autonomy
sudo install -d -m 0755 /opt/daemon/state/phoenix
sudo install -m 0644 automation_probe.py /usr/local/lib/daemon/automation_probe.py
sudo install -m 0644 autonomy_observer.py /usr/local/sbin/daemon-autonomy-observer
sudo install -m 0644 daemon-autonomy-observer.service daemon-autonomy-observer.timer /etc/systemd/system/
```

Build `/etc/daemon/autonomy-targets.json` privately from the example, owned root with mode 0600. Each host requires its actual required timers/services. Omit `address` for the controller. For an already-authorized Proxmox guest transport, use its hypervisor address and numeric `guest_id`. Pin SSH host keys through the established trust process; never disable verification.

```sh
sudo systemd-analyze verify /etc/systemd/system/daemon-autonomy-observer.service /etc/systemd/system/daemon-autonomy-observer.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-autonomy-observer.service
sudo systemctl show daemon-autonomy-observer.service -p Result -p ExecMainStatus
sudo systemctl enable --now daemon-autonomy-observer.timer
sudo systemctl list-timers daemon-autonomy-observer.timer
```

Review the local receipt `/opt/daemon/state/phoenix/automation-current.json`. Verify each registry entry, required service and expected schedule. Stop on unknown transport, missing required units or malformed evidence; preserve those findings. Do not weaken authentication. The registry must evolve with inventory changes; it cannot discover a host omitted from its own inventory.

For existing Phoenix, review the two narrow integration patches against the exact installed files before applying. Prepend `autonomyPanel` to the existing command module and render it in the security coverage view using `data.freshness_watchdog.automation`. Preserve existing helpers and escaping. The existing API already passes through that receipt. Update the command asset cache version and validate the ES module. The metric exporter must include the same `automation` source as the freshness supervisor. Reload only the exporter after validating Python; no application restart is required. These integration snippets are not a standalone Phoenix installer.

## Scheduling repair

Nine recurring controller collectors were stranded in elapsed state with no running worker. After reviewing their sources and consumers, each received a timer drop-in retaining its original 30- or 60-second interval:

```ini
[Timer]
OnUnitActiveSec=
OnUnitInactiveSec=60s
OnActiveSec=5s
```

Use the actual previous interval, not an arbitrary universal value. Clearing the monotonic trigger also removed the previous boot trigger in the observed configuration; the explicit activation trigger was necessary. Reload systemd and restart only the affected timers. Verify two successive native cycles and updated consumer receipts; do not repeatedly start the workers manually to simulate scheduling success.

Affected collectors: argus-decision, argus-observer, arrakis-metrics, security-impact, security-pattern-reasoning, security-pattern-synthesizer, security-pattern-trend, security-pipeline-integrity (all daemon-prefixed), and phoenix-argus-evidence. These collect or derive evidence; they do not authorize automated actions against targets. The current controller inspection reports no schedule failures following repair.

## Other repaired dependencies

Plex certificate renewal now waits for the actual served certificate fingerprint and active service within a bounded deadline instead of immediately failing while the listener starts. Existing active-session deferral, certificate validation and rollback remain. The live renewal receipt reports installation and served-certificate match on October 26. The helper has delayed-listener, wrong-certificate and deadline regression coverage; the entire certificate deployment worker is not included in this component.

The Seerr updater now requires its native user manager, sets HOME/runtime/bus variables after runuser, uses a writable non-root working directory, and uses Podman's supported CPU period/quota options. Rootless runtime validation passed. The candidate then failed the dependency security audit and was not installed. Its structured outcome is security_blocked; service failure remains visible. No audit bypass or automatic dependency rewrite was applied. This component does not include the complete application updater.

## Verification and limits

Twelve regression tests passed. Live inspection recovered controller scheduling and continued to report three AIDE integrity findings, one rejected application-update candidate and one unavailable host probe. AIDE exit codes 1–7 mean differences requiring investigation, not proof of malware and not permission to accept a new baseline. The Seerr candidate audit reported high/critical dependencies; that does not establish the installed application's exact affected package set.

MON returned `daemon_monitoring_source_healthy{source="automation"}` equal to zero while findings remained. This is intentional. A fresh failing result must not be shown as healthy or repeatedly restarted as if stale. Phoenix presents host/unit/reason and the observation window. Continuous observation resets on faults, unknown hosts or gaps over 15 minutes. Seven healthy days are necessary but not sufficient: end-to-end application and restore acceptance remain distinct requirements.

Remaining work: attribute integrity differences to verified packages or authorized changes; assess the rejected update candidate; validate recovery scenarios and complete the observation window. No claim of complete autonomy, full application recovery or a passed seven-day observation is made.

## Rollback

Disable the new observer timer first. Restore only checkpointed observer files, inventory, supervisor/exporter integrations and the affected UI asset; preserve unrelated subsequent changes. Restore the nine timer drop-ins individually if needed, then daemon-reload and rearm the affected timers. Verify downstream freshness and MON after rollback. Do not reset integrity baselines, clear security findings, reboot guests or replace whole historical configurations as part of rollback.


## October 26 follow-up: all registered hosts inspectable

The Wazuh gap is resolved with a dedicated controller-only SSH key. The key is restricted to one forced read-only command, `autonomy-probe`, with forwarding and interactive use disabled. The host public key was pinned through the previously authenticated console. A live arbitrary-command test returned 126, while the intended probe reported four schedules and three core services healthy. Password policy and disabled QEMU guest-exec were preserved. All 13 registered hosts now return data; after adding the daily attribution jobs, the registry contains 241 schedules.

`restricted_probe.py` is the actual forced-command wrapper. Install it as `/usr/local/sbin/daemon-autonomy-read-only`, root-owned mode 0755, with the probe at `/usr/local/lib/daemon/automation_probe.py` and its fixed local inventory at `/etc/daemon/autonomy-probe.json` (root 0600). The wrapper rejects every original command except the literal `autonomy-probe`; it does not execute client-supplied arguments. It requires the same Python probe revision as the controller.

Create the dedicated identity on the controller with `ssh-keygen -t ed25519`; keep its private key root-readable locally. Through existing authorized target access, append only its public key with this options prefix (replace the explicit placeholder):

```text
from="<CONTROLLER_ADDRESS>",restrict,command="/usr/local/sbin/daemon-autonomy-read-only" <PUBLIC_KEY>
```

Pin the target public host key obtained through the established trusted channel in a dedicated known-hosts file. Set `forced_probe: true`, `identity_file`, `known_hosts` and `address` in this target's private observer inventory; remove `guest_id`. A transport test must show intended-command success and arbitrary-command rejection before changing the active registry. Do not restart SSH or weaken existing authentication. Rollback restores the previous registry and removes only this dedicated public-key entry and wrapper. The deployment checkpoint contains the original authorized_keys; do not overwrite later unrelated key changes.

## Automated integrity attribution

`integrity_triage.py` reads the latest timestamped AIDE report and compares its listed regular files against installed RPM digest records. It checks parsed counts against report totals, refuses symlink traversal, checks for file replacement/modification during hashing, and accepts only SHA-256/384/512 for byte attribution. Generated RPM ghost files, directories, files without recorded hashes, removed/unowned paths and true digest differences remain distinct review categories. Matching package bytes do not prove metadata integrity or the authenticity of the RPM database.

Install on each participating RPM-based Enterprise host:

```sh
sudo install -m 0700 integrity_triage.py /usr/local/sbin/daemon-integrity-triage
sudo install -m 0644 daemon-integrity-triage.service daemon-integrity-triage.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/daemon-integrity-triage.service /etc/systemd/system/daemon-integrity-triage.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-integrity-triage.service
sudo systemctl show daemon-integrity-triage.service -p Result -p ExecMainStatus
sudo systemctl enable --now daemon-integrity-triage.timer
```

Prerequisites are the existing AIDE report layout, Python RPM bindings, and a protected `/var/lib/daemon/integrity` directory. The timer runs daily at 06:20 UTC with up to five minutes of jitter and persistent catch-up. It is independent of Phoenix. The service has a 30-minute deadline, 256 MiB memory limit, 50% CPU quota, idle I/O priority and read-only system protection except its result directory. Add its timer to the required host inventory. Rollback disables only this timer and restores its checkpointed files; no baseline restoration is necessary because the process never modifies baselines.

The summary and detailed attribution remain root-readable on the target. The observer exports aggregate counts only. Phoenix displays checked-file count, package-content matches, byte differences and receipt time beside the integrity finding. Reports older than 36 hours are explicitly stale. No raw file inventory or content is exported in this component.

The first successful triage covered 1,377 entries on Plex, 7,185 on Media Ops and 3,861 on the downloader. Package-byte matches numbered 425, 3,278 and 2,710 respectively; remaining digest differences numbered 6, 14 and 10. Other entries require metadata/generated/local-file review. These are dated observations, not permanent totals. The inspected differing Media Ops package files included no non-configuration executable under `/usr/bin` or `/usr/sbin`; that limited check is not a malware-free certification.

The failed Seerr updater now reports the specific security-gate outcome only when its structured blocked receipt is at least as recent as the failed execution. An old blocked receipt cannot relabel a newer unrelated failure. Attention remains asserted. The installed version was 3.5.0 and rejected candidate v3.5.1; [upstream release notes](https://github.com/seerr-team/seerr/releases/tag/v3.5.1) identify the candidate's Node.js certificate-trust security fix. This makes resolving the candidate audit important; it does not justify bypassing it.

Twenty regression tests pass after the transport, parser and classification additions. Live checks still report three integrity reviews and the blocked updater. No inspection hosts are unknown. The observation window has not passed and application recovery acceptance remains outstanding.
