# Unattended workflow observation

Deployed and checked October 26, 2026 UTC. This extends the existing Phoenix coverage view and MON metrics; it is not an autonomous repair engine or proof that the lab can already operate unattended for seven days.

## Why this exists

Fresh dashboard collectors concealed failed underlying scheduled jobs. The observer inspects registered Enterprise Linux timers, required services and failed service units independently of browser sessions. It preserves security findings instead of making the dashboard green by accepting new integrity baselines.

The first live inventory contains 13 hosts, 238 enabled schedules and 26 required services. Twelve hosts returned inspection data; Wazuh's guest-execution transport is deliberately disabled. Wazuh remains unknown for this additional inspection, not declared offline or covered. Existing Wazuh service monitoring is separate.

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

Remaining work: resolve the Wazuh inspection transport without weakening its policy; attribute integrity differences to verified packages or authorized changes; assess the rejected update candidate; validate recovery scenarios and complete the observation window. No claim of complete autonomy, full application recovery or a passed seven-day observation is made.

## Rollback

Disable the new observer timer first. Restore only checkpointed observer files, inventory, supervisor/exporter integrations and the affected UI asset; preserve unrelated subsequent changes. Restore the nine timer drop-ins individually if needed, then daemon-reload and rearm the affected timers. Verify downstream freshness and MON after rollback. Do not reset integrity baselines, clear security findings, reboot guests or replace whole historical configurations as part of rollback.
