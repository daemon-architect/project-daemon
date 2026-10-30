# Deployment, acceptance and recovery

[Component](README.md) · [Source](source/) · [Manifest](source-index.json)

## Targets and prerequisites

| Role | Verified runtime on October 29 | Dependencies |
|---|---|---|
| CTRL | x86_64 Debian 13 Trixie, Python 3.13.5 | Existing Phoenix API/frontend and fixed collectors; systemd, OpenSSH client, curl, distribution `dpkg`; protected registry/policy; recovery producers; existing control exporter |
| MON | x86_64 Debian 13 Trixie, Python 3.13.5 | Existing Grafana, OpenSSL, internal CA chain and server identity; Prometheus/Alertmanager and authorized controller scrape |
| Forge | Proxmox 9 on x86_64 Debian 13, Python 3.13.5 | `python3-apt`, `pvesh`, `pvesm`, native cluster status, configured security/logging services; fixed update broker and independently validated configuration backups |

No added VM, CPU allocation, listening port or daemon is required. Existing resource allocations are preserved. Scanner maintenance also requires its existing PyYAML environment, reviewed Nuclei binary, service account, scratch directory, three approved templates and provenance receipt. It is not a fresh engine installer.

Base inputs are documented in [update readiness](../../../automation/internet-update-readiness/README.md), [unattended workflows](../unattended-workflows/README.md), [persistent observer calendars](../observer-calendar-recovery/README.md) and [hypervisor updates](../../proxmox/hypervisor-updates/README.md). Those are retained deployment history. This overlay supersedes their old fixed-vote requirement, old roster counts, readiness hold coupling and findings-as-execution-failure interpretation. Do not rerun historical topology installers against current membership.

Keep the existing registry rather than copying a generic inventory. Each registry target supplies `name`, required `timers` and `services`, optional `timer_exceptions`, and exactly its established transport: local, pinned SSH, fixed guest-agent ID, or forced read-only probe. A guest-agent target's `address` is its hypervisor, not the guest. Never treat it as a direct guest SSH address. Do not import executable update entrypoints to discover targets; the activation helper extracts only a literal allowlist through AST.

Local policy schemas, with **values supplied privately from verified inventory**, are:

```json
{
  "maintenance_hold": true,
  "forge_address": "<VERIFIED_HYPERVISOR_MANAGEMENT_ADDRESS>",
  "monitor_address": "<VERIFIED_MON_MANAGEMENT_ADDRESS>",
  "hosts": [
    {
      "name": "<UPDATE_OWNER_LABEL>",
      "role": "<core|plex|media_ops|media_download>",
      "address": "<VERIFIED_ADDRESS_OR_OMIT_FOR_LOCAL>",
      "units": ["<EXISTING_UPDATE_TIMER>"],
      "receipts": {"<JOB_LABEL>": "<EXISTING_RECEIPT_PATH>"}
    }
  ]
}
```

Media owner rows additionally need their actual `vmid`. Existing roles and receipt labels must be retained; do not replace an installed policy with this schema example. Permits are root-owned mode 0600, machine-bound and valid for 25 minutes. The hypervisor's existing root-only policy adds `expected_nodes`, a nonempty exact list containing its local hostname, alongside existing `hostname` and `machine_id`. This list expresses expected native membership; it cannot force quorum or make an offline node healthy.

## Ordered overlay

1. Copy this reviewed component to each target using its existing authorized transport. Keep the full component directory together. Authenticate SSH keys through the established trust path; never disable host-key checking. Confirm the runtime, actual source hashes, known management path, fresh recovery and current service health. Stop if a prerequisite or deployment identity differs.

2. Run the focused tests and review the plan on the appropriate target:

```sh
python3 -B -m unittest discover -s source -p 'test_*.py' -q
python3 install_overlay.py --role ctrl
```

`--role mon` needs `--ca-dns '<ISSUING_CA_DNS>' --grafana-dns '<GRAFANA_CERTIFICATE_DNS>'`. Replace both placeholders privately with names present in the actual certificates and DNS. `--role forge` requires the existing policy's explicit native membership first. The plan validates source hashes and required base files. It does not execute any service or change a hold.

3. Apply only the reviewed role on its named target:

```sh
sudo python3 install_overlay.py --role ctrl --apply
sudo python3 install_overlay.py --role mon --ca-dns '<ISSUING_CA_DNS>' --grafana-dns '<GRAFANA_CERTIFICATE_DNS>' --apply
sudo python3 install_overlay.py --role forge --apply
```

These are three different machines, not three commands for one machine. The installer checkpoints original files under `/var/backups/daemon/collector-autonomy-<timestamp>`, adds import helpers before their callers and changes no service state. The worker copies are actual deployment source; only Grafana endpoint values are template substitutions. The installer itself is a reconstructable overlay tool, **not the tool used for the site's original deployment**, and its root apply path has not received a clean-room acceptance test. Review it before use.

4. On CTRL, inspect scheduled writers **before** removing legacy holds. The obsolete dated recovery coordinator was the source of recurring holds. The confirmed obsolete service/timer was stopped, disabled, archived and removed. Keep that original checkpoint locally; do not re-enable it on rollback. Remove an old one-time required timer only when its repeating replacement is current. Do not delete every dated job or hold directory by pattern.

The deployed readiness observer ignores installation-only holds for its own schedule while enforcing them before issuing permits. Its quarter-hour drop-in is `units/readiness-calendar.conf`; the service directory's two-minute drop-in is `units/service-directory-calendar.conf`. Both clear previous trigger types rather than adding overlapping schedules. Use `systemctl cat` and `systemctl show` to inspect the effective result.

5. Validate and reload native unit definitions on each changed system:

```sh
sudo systemctl daemon-reload
sudo systemd-analyze verify /etc/systemd/system/daemon-coverage-freshness.service /etc/systemd/system/daemon-coverage-freshness.timer
sudo systemctl restart daemon-internet-update-control.timer daemon-service-directory.timer
sudo systemctl start daemon-autonomy-observer.service
sudo systemctl start daemon-internet-update-control.service
```

The last four named units are CTRL units. Starting readiness **can renew gated installation permits**. First verify backup/recovery, maintenance policy and source identity. Never run an installation unit merely to test collection. The existing `daemon-control-exporter.service` must be restarted once to load its changed import; this is the only exporter process and introduces no listener. Do not restart Phoenix or media applications for these changes.

The existing watchdog callback includes `watchdog_supervision.py` after API liveness. Its 150-second deadline is the provided drop-in. Existing API recovery behavior remains; the new supervisor cannot restart a media application or reboot a guest. The guardian pause path is `/etc/daemon/coverage-freshness.pause`. An explicitly disabled/masked guardian is reported rather than silently enabled by its supervisor.

6. MON already had three freshness/recovery rules. This repair added `PhoenixAutomationSecurityFindings`, a five-minute warning for a positive findings count, so healthy collection cannot silence integrity review. The full current file is `units/prometheus-supervision.yml`, included through the existing rule glob. Inspect loaded groups first; do not create a second scrape job, exporter or duplicate group. Retain a private copy of the existing rule file before replacement. Validate with the distribution's `promtool` if available. This MON has no installed `promtool`; the actual change first parsed its expression through the native query API, reloaded the existing process in place, and verified the new rule's native health, with automatic file restoration/reload on failure.

```sh
sudo install -m 0644 units/prometheus-supervision.yml /etc/prometheus/rules/daemon-monitoring-supervision.yml
sudo systemctl kill --kill-whom=main --signal=HUP prometheus.service
curl -fsS http://127.0.0.1:9090/api/v1/rules
```

Run the last read-only query locally on MON; inspect the specific named rules without exporting raw monitoring configuration. Require all four rules loaded with health `ok`; a pending/firing integrity warning is expected while findings remain. If native reload fails, restore the checkpointed rule file and repeat SIGHUP. No Prometheus service restart or integrity-baseline change is part of this operation.

7. Grafana renewal uses its existing timer. Observe the next scheduled cycle or intentionally invoke the existing renewal unit only during approved maintenance; a renewal can restart Grafana. The original certificate, key/public-key comparison, SAN/subject comparison, trusted chain, health and rollback remain. Its worker timeout is 240 seconds, including the bounded 90-second readiness check. Do not use `--force` as a routine health check.

8. Scanner maintenance retains only an exact previously approved template when upstream violates protocol scope. Reconstruct the three approved templates and `review.json` through the existing signed-engine/provenance process before running this overlay. Unknown or modified fallback bytes stop maintenance. Binary updates still require separate artifact review. Do not relax the schema or disable signatures to get a green receipt.

9. Installation schedule release is separate from observation deployment. Confirm both NAS pools online/unlocked, fresh exact critical recovery membership, media backup files with successful logs, native Forge preflight and current critical collector receipts. Only then review/remove the **specific obsolete** hold markers/drop-ins for `daemon-enterprise-update-cycle.timer`, `daemon-hypervisor-updates.timer` and `daemon-threadfin-update.timer`. A real maintenance hold remains authoritative. Native schedules, canary health, playback deferral and no-reboot policy continue afterward. A future failed recovery check expires permits and blocks installation.

10. Apply the narrow UI patch only to the expected R69.4 source, after retaining both files:

```sh
python3 - <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, 'source')
from patch_update_view import patch_script, patch_index
root = Path('/opt/daemon/phoenix-next/web')
# Write candidates first, review the exact diff, then install through the site's checkpointed deployment path.
Path('command.js.candidate').write_text(patch_script((root/'command.js').read_text()))
Path('index.html.candidate').write_text(patch_index((root/'index.html').read_text()))
PY
```

The assertions stop on an unexpected base release. This is not a full Phoenix installer. R69.5 must appear in the masthead; update owners use either a current per-host check or every member of the core group. Unknown evidence cannot become zero pending reboots. The standalone module does not fabricate a group's kernel or boot date.

## Acceptance

Require actual **native scheduled** ticks after the initial manual refresh, not just a successful unit start. Check effective next/last trigger, unit `Result`/`ExecMainStatus`, observation age and two successive producer receipts. The service directory must remain current through at least a full two-minute cycle. Use these read-only commands on CTRL:

```sh
systemctl list-timers daemon-coverage-freshness.timer phoenix-watchdog.timer daemon-internet-update-control.timer daemon-service-directory.timer
systemctl show daemon-coverage-freshness.service daemon-autonomy-observer.service daemon-internet-update-control.service -p Result -p ExecMainStatus
systemctl show phoenix-cerberus-observer.service phoenix-watchdog.service -p TimeoutStartUSec
```

Inspect `/opt/daemon/state/phoenix/coverage-freshness-current.json`, `watchdog-supervision-current.json`, `automation-current.json`, `internet-updates-current.json` and `services-current.json` locally. Their timestamps must be current, the exact contract set represented, missing hosts visible, explicit findings retained and no unbounded recovery loop present. Do not export whole local state files.

On MON's loopback Prometheus API, verify:

```promql
daemon_monitoring_supervisor_available{job="daemon_ctrl"}
daemon_monitoring_supervisor_attention{job="daemon_ctrl"}
count(daemon_monitoring_source_healthy{job="daemon_ctrl"})
sum(daemon_monitoring_source_findings{job="daemon_ctrl"})
time() - daemon_monitoring_supervisor_timestamp_seconds{job="daemon_ctrl"}
```

The accepted sample returned 1, 0, 19, 3 and a current age. The count includes the expected-offline scanner; it is **not 19 healthy active scanners**. All three freshness/recovery rules were loaded, healthy and inactive. The separate security-findings rule was loaded and healthy; its warning remains active while the three findings await attribution. View `/#security-coverage`, expand freshness checks, then `/#updates` and the overview in desktop and mobile layouts. Verify no undefined labels, stale summary, lost findings, browser errors or false reboot count. The automated browser used a TLS exception; client certificate trust is a separate prerequisite and was not proved by this visual test.

## Stop conditions and rollback

Stop for unknown inventory, untrusted transport, missing recovery, native quorum failure, timer/schema drift, modified template fallback, failed signature, missing kernel files, invalid certificate identity, exhausted recovery budget or unavailable consumer evidence. Do not clear the failure, change a security baseline or bypass a gate to pass acceptance.

Disable only the affected **installation** schedule when containing an updater fault; leave safe observation running. Do not kill an active package transaction. For file rollback, use the private checkpoint's manifest and originals, compare each current file with its recorded post-change hash, and restore only unchanged-by-other-work destinations. Remove only files whose manifest says they were newly created. Restore modes/ownership, run `systemctl daemon-reload`, reload the existing exporter when its module changes and rearm only affected timers. Restore the UI files together and change their cache version together.

Never restore the obsolete coordinator or retired membership requirement. Keep newly observed failures visible and run native acceptance again. Certificate renewal has its own same-key/old-certificate rollback. Package downgrade, automatic guest restore, host reboot, baseline acceptance and secret recovery are outside this overlay.
