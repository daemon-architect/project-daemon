# Automatically include new schedules

[Component source and prerequisites](README.md) · [Inventory checkpoint](../../../docs/inventory/enterprise-20261027.md) · [Verification receipt](schedule-discovery-verification.json)

The saved timer registry missed the observer's own enabled schedule. A future job could therefore exist without its timer state being checked. The probe now unions registered requirements with currently enabled or runtime-enabled system timers on every five-minute collection. Registered jobs stay required when disabled or missing. The new schedules gain observation only; they do not gain repair permissions.

## Data and failure boundaries

`systemctl list-unit-files --type=timer --state=enabled,enabled-runtime --no-legend --no-pager` supplies the discovery set. Unit names and states must match the expected schema, and the union is bounded to 512 timers per host. Unknown inventory format or an exceeded bound fails the probe instead of claiming success. The existing observer reports that host unavailable. The existing failed-service, integrity, security-gate and required-service checks remain active.

The receipt adds `registered_timer_count`, `discovered_timer_count`, `newly_observed_timers` and `timer_scope`. Phoenix's existing Security coverage → Unattended operation panel uses the total checked count. The main controller executes the new source on ordinary transports; Wazuh's existing forced-command endpoint has the same source. Its restricted key, wrapper and command policy are unchanged.

Host discovery is still explicit. This does not automatically enroll a new machine or include cron, user-session timers, containers' own schedulers or application transactions. An enabled timer does not prove its action succeeded; failure receipts and application acceptance remain separate. No baseline reset, arbitrary restart or automatic firmware update was added.

## Deploy on an existing probe installation

Prerequisites: Python 3, systemd, the established observer and authorized host transport, a reviewed private target registry and the current probe source. The verified controller is Debian 13/Python 3.13.5; the restricted endpoint is the existing Rocky Linux Wazuh host. This is an upgrade procedure, not a fresh Phoenix or Wazuh installer.

```sh
cd implementations/monitoring/unattended-workflows
python3 -B -m unittest discover -s . -p 'test_*.py'
sha256sum automation_probe.py
# Expected source: cda2ce62e4e3dccd93fb03826f7a8eb7cb552ef760a04e235c24a7fdac27828b
sudo python3 install_schedule_discovery.py \
  --apply automation_probe.py \
  --expected-sha256 733fb0cb39f946a28233a4bfe9473685a5ba0e8d1ef29f236a6326a5d9fc93ff
```

Run that command locally on the controller and on the existing restricted Wazuh probe host. The installer checks the exact previous digest, validates Python, retains a root-only copy and manifest below `/var/backups/daemon/schedule-discovery-*`, preserves mode, atomically replaces only the probe and restores SELinux labeling where available. A source mismatch stops the change. Running against the already-installed new source is idempotent. The production deployment used the equivalent exact-source/checkpoint transport; the standalone installer supplies the reproducible on-host path.

Do not restart services or manually run the observer to simulate scheduling acceptance. Wait for its normal five-minute cycle, then inspect `/opt/daemon/state/phoenix/automation-current.json`: thirteen available registered hosts, current timestamps, the new counters and the same unresolved findings. In the observed cycle the controller discovered its previously omitted timer and the total rose from 244 to 245. Check the ordinary signed-in Phoenix view on desktop and mobile. Headless browser checks used an internal-certificate exception and do not establish client CA trust.

## Stop and rollback

Stop for source drift, parser failure, unavailable hosts, unexpected service state or changed scope. Do not drop a required registry entry to clear a warning. To restore a checkpoint created by the standalone installer:

```sh
sudo python3 install_schedule_discovery.py \
  --rollback /var/backups/daemon/schedule-discovery-REPLACE_WITH_CHECKPOINT
```

Rollback refuses a checkpoint outside the expected directory, a mismatched original digest, or a changed current source. Restore the original on both probe hosts and verify the next native receipt. The production transport checkpoints contain the original file without this installer's manifest; restore those original files through the established privileged management path, verify the recorded before digest and restore SELinux labels. No scheduler, recovery policy or registry rollback is needed because none changed.

Eight new discovery tests plus the existing suite total 41 passing tests. Tests cover newly enabled jobs, retained missing requirements, runtime-enabled instances, duplicates, invalid names/configuration, the bound and a discovered failed schedule. Live native-cycle and actual desktop/mobile UI checks passed. Unattended-operation acceptance remains incomplete while the four findings and separate recovery/security checks remain open.
