# Install and operate the integrity evidence overlay

[Component](README.md) · [Source manifest](source-index.json) · [Acceptance](acceptance.json)

## Prerequisites and order

This is an overlay for the existing Enterprise monitoring environment, not a fresh OS/Phoenix installer. The measured media runtime is Rocky Linux 10.2 with system Python 3.12.15; the controller is Debian 13 with the existing collector/API/frontend. Media hosts need their existing Python RPM binding, AIDE, shadow-utils and SELinux tools. Nginx is optional and checked only where already installed. No package installation, OS change or resource allocation was performed.

The existing role dependencies are [unattended workflows](../unattended-workflows/README.md) and [collector autonomy](../collector-autonomy/README.md). Their source is required for the preserved observer regressions. Trust and authorized management access, application placement, recovery gates and private site policy remain external prerequisites. The actual probe/worker files and narrow UI overlay are supplied; no private transport helper is required for the published commands.

Deploy host helper → host triage worker → successful private receipt → controller consumer → UI. Do not publish a consumer that requires evidence before its producer supplies it. Inspect every current registered consumer, including restricted probes, before changing shared source. The restricted Wazuh probe was verified compatible and left unchanged; do not overwrite host-specific probe code merely to make hashes identical.

## Tests and source review

Run from this component directory in the repository:

```sh
python3 -B -m unittest discover -s source -p 'test_*.py' -q
```

The suite imports the existing observer from the sibling `collector-autonomy/source` directory. It checks bounded schemas, source freshness, count consistency, privilege indicators, symlink behavior, unexpected UID-zero/duplicate accounts, missing-home warnings, fixed nginx command scope, forced SSH restrictions and observation-window behavior. Review `source-index.json` against copied source bytes. Stop for unknown files, protocol drift or different base source.

## Host deployment

On **each of the three established media hosts**, use its existing authorized root management path. Verify actual paths/unit definitions and record a private checkpoint of current files, modes, ownership, receipts and baseline SHA-256 before editing. The native profile uses `/var/lib/aide/aide.daemon.db.gz`; do not assume the distribution-default database. This change must not initialize/update that database.

```sh
sudo install -d -m 0755 /usr/local/lib/daemon
sudo install -m 0644 source/integrity_validation.py /usr/local/lib/daemon/integrity_validation.py
sudo install -m 0644 source/integrity_triage.py /usr/local/sbin/daemon-integrity-triage
sudo systemctl start daemon-integrity-triage.service
sudo systemctl show daemon-integrity-triage.service -p Result -p ExecMainStatus -p Nice -p IOSchedulingClass
sudo systemctl list-timers daemon-integrity-triage.timer
```

The existing unit invokes the worker through `/usr/bin/python3`; preserve any stricter original mode. Install helper before caller and compile/review candidates before atomic replacement. The supplied unit definitions document the existing service and timer. For an already provisioned host, compare them rather than blindly replace active definitions. Their calendar is 06:20 UTC daily, plus up to five minutes jitter, persistent after downtime; the schedule was not changed. The daily AIDE scan is a separate prerequisite.

Expected private output: `/var/lib/daemon/integrity/triage-current.json` and `triage-details.json`, root-owned mode 0600. The summary retains original counts/status and adds schema-version-1 `validation` with exact categories, metadata counts and four fixed native check IDs. On nginx hosts its daily row is `observer_required`, explicitly not a passed check; the controller completes it below. On a host without nginx it is `not_applicable`. Source-report age must remain within 36 hours. The baseline digest must match the pre-change digest. Do not copy raw details to Git or public dashboards.

## Controller and UI deployment

Before replacement, compare the supplied probe with the current `/usr/local/lib/daemon/automation_probe.py`, retain a checkpoint, compile it and exercise it through the existing read-only collector against **all registered targets**. A restricted forced-command target may execute its own compatible local probe rather than transmitted source. No arbitrary command, guest-agent or new SSH identity is required.

```sh
sudo install -m 0644 source/automation_probe.py /usr/local/lib/daemon/automation_probe.py
sudo systemctl start daemon-autonomy-observer.service
sudo systemctl show daemon-autonomy-observer.service -p Result -p ExecMainStatus
sudo systemctl list-timers daemon-autonomy-observer.timer
```

The existing observer runs every five minutes. Only a valid media-integrity receipt can request the fixed nginx test; the executable/arguments are constants, not caller input. Its timeout is ten seconds. The test may open nginx log files but performs no reload/restart or configuration write. Other native validation remains in the daily job's unchanged sandbox. If the management-side self-test cannot run, it stays unavailable/failing and produces a finding, not a false pass.

Prepare the R69.5-to-R69.6 UI candidates without touching the deployed files:

```sh
python3 - <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, 'source')
from patch_integrity_view import patch_script, patch_index
base = Path('/opt/daemon/phoenix-next/web')
Path('command.js.candidate').write_text(patch_script((base/'command.js').read_text()))
Path('index.html.candidate').write_text(patch_index((base/'index.html').read_text()))
PY
node --input-type=module --check < command.js.candidate
```

The patch fails on an unexpected base version. Review its exact diff and checkpoint both live files before installing candidates through the site's established atomic deployment procedure. Preserve owners/modes, deploy script/index together and use the new asset query. No API/application restart is needed. The masthead must show R69.6.

## Native acceptance

Require a successful native triage unit, not only a successful standalone Python function. Its sandbox can change command behavior. Verify both producer and consumer:

- Unchanged original baseline hash and original AIDE findings; no reset/initialization command was run.
- Daily category totals equal the original entry count; unknown schema/counts are not silently dropped.
- Five-minute observer shows all 12 registered hosts available, zero workflow execution issues and the three retained integrity findings.
- SELinux/group/account checks show actual pass/warning/failure. Missing-home warnings remain warnings; unexpected UID-zero/duplicate accounts fail the structural check.
- Applicable nginx rows show a real management-probe timestamp and pass; an offline/unavailable test must remain explicit.
- Independent MON retains 19 source contracts and current supervisor evidence. Freshness recovery is separate from the dedicated integrity warning.
- In Phoenix Security coverage, expand Unattended operation. Confirm separate workflow/security statuses, three native-validation blocks, explicit uncertainty, current dates and no raw paths/account output. Check desktop/mobile, stable expanded details, no overflow and no browser errors.

Observe the next genuine scheduled five-minute cycle after initial refresh. Readiness/scheduling success is not a package installation, full restore, cold boot or seven-day acceptance. Browser automation using a TLS exception is not a certificate trust test.

## Failure and rollback

Stop for missing baseline, source/schema drift, bad counts/timestamps, unknown consumer behavior, unavailable metadata, unexpected privileges, unsafe accounts, native configuration failure or changed baseline hash. Do not reset AIDE, weaken a sandbox or suppress the finding to pass acceptance. Investigate the named condition through its existing protected access path.

Retain native scans and observation while containing a consumer fault. Restore only checkpointed files whose current hashes still match this deployment; preserve later unrelated changes. Roll the controller probe and UI back together if their contract changes, then restore the previous host triage worker before removing its new import helper. Re-run the native triage unit and the observer to obtain real rollback evidence. No package downgrade, VM restore, host reboot, authentication edit or baseline acceptance is part of this rollback.

The deployment was verified in the established environment. A clean-room reconstruction and automatic approval of the historic differences have not been tested or claimed.
