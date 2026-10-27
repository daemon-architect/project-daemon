# Phoenix R67: autonomous coverage freshness

> **Deployed cadence update — October 27:** The base timer and earlier completion-relative override are superseded by a later calendar override after an elapsed-state stall. [Current scheduling source, all affected observers, acceptance and rollback](../monitoring/observer-calendar-recovery/README.md). Collector and recovery policy are unchanged.

System context: [phoenix](../../docs/infrastructure/phoenix.md) · [wazuh](../../docs/infrastructure/wazuh.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

Deployed 2026-10-25. Existing collection timers did not independently prove that their output remained fresh. The new controller watchdog checks top-level and nested timestamps every minute, verifies the expected schedules, and refreshes only allowlisted read-only collectors when evidence is missing, unavailable or expired.

The live browser investigation found current Wazuh evidence, 13 agent rows and no stale-connection labels or JavaScript errors. The reported all-stale condition was not reproduced; this release does not claim a proven cause for that earlier display. Forge-02 initially had package records without a completed synchronization timestamp; its next scheduled sync completed without an agent restart.

## Behavior and limits

- Wazuh, endpoint coverage and coverage-health evidence: 180-second limit; indexed-alert evidence: 600 seconds.
- Delivery receipts: 1,200 seconds. Network feed coverage: 720 seconds. Deep-status evidence: 180 seconds.
- Recovery cooldown: 900 seconds; at most three attempts per collector in a rolling 24 hours.
- A running collector is never killed or restarted. Recovery queues a collector run and restores its expected timer; success requires fresh evidence on a later check.
- `/etc/daemon/coverage-freshness.pause` suppresses recovery while continuing observations.
- No agent restarts, host reboots, package installation, firewall changes or alert deletion are permitted by this watchdog.
- This does not test every browser session, prove every log reached its destination, or certify security compliance. Existing per-agent recovery and delivery evidence remain separate.

Phoenix displays the watchdog receipt in **Systems → Security coverage → Automatic freshness checks**, including each check, issue and recovery action. The watchdog itself becomes stale in the view after 180 seconds without a new receipt.

![Actual deployed watchdog panel](watchdog-panel.png)

Screenshot captured 2026-10-25 from the deployed interface; only the non-sensitive watchdog panel is included. It shows current collector evidence, not a claim of zero vulnerabilities.

## Files and deployment

`watchdog.py` is the actual deployed standard-library implementation. `test_watchdog.py` exercises timestamps, nested stale evidence, unavailable sources, cooldown, daily limits, queued recovery and maintenance suppression using temporary fixtures and mocked system commands. The API and UI patches expose its result. Apply patches only against the matching deployed source; retain a checkpoint first.

Controller installation paths:

- `/usr/local/sbin/daemon-coverage-freshness`
- `/etc/systemd/system/daemon-coverage-freshness.service`
- `/etc/systemd/system/daemon-coverage-freshness.timer`
- Receipt: `/opt/daemon/state/phoenix/coverage-freshness-current.json`
- Private attempt history: `/var/lib/daemon/coverage-freshness/`

```sh
python3 test_watchdog.py
install -m 0700 watchdog.py /usr/local/sbin/daemon-coverage-freshness
install -m 0644 daemon-coverage-freshness.service /etc/systemd/system/
install -m 0644 daemon-coverage-freshness.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now daemon-coverage-freshness.timer
systemctl start daemon-coverage-freshness.service
systemctl status daemon-coverage-freshness.timer
```

Prerequisites: the documented collector units, state directory, root-owned installation paths and systemd. Do not point this script at unrelated services. The API change requires a Phoenix API restart; the static release is switched atomically. R66 remains available as the previous static release. Rollback means stop/disable the new timer, restore the checkpointed API and static release, restart only the API, and verify the original collectors still run. Retain receipts as historical evidence.
