# RelayX health: native coverage, indexed proof and Phoenix

[RelayX](../../docs/infrastructure/relayx.md) · [Caladan](../../docs/infrastructure/caladan.md) · [Forge-02](../../docs/infrastructure/forge-02.md) · [Phoenix](../../docs/infrastructure/phoenix.md) · [Connections](../../docs/infrastructure/connections.md) · [Automation explanation](../../docs/reference/automation.md#relayx-native-health-and-hardening)

## Current implementation

Deployed and verified 27 October 2026 UTC (26 October local). The original health routine omitted five newer bond members. Observer v2 preserves the original critical ports and discovers Ethernet members of configured bonds on each run. It currently reports fourteen ports, including all four Caladan and both Forge-02 members. Native execution, indexed receipts and the actual Phoenix desktop/mobile detail passed. [Measured evidence](verification.json).

![Actual deployed RelayX detail](phoenix-relayx-health.png)

Captured from authenticated Phoenix **Operate → Traffic paths → Detection and switch health → RelayX health logging**. Only the expanded RelayX panel is included. It shows fourteen reported ports, Caladan 4/4 and Forge-02 2/2 carrier evidence; it does not prove LACP distributing state. Capture-loss warnings remain separate and active. The headless visual check did not test client CA trust.

The [original inline body](scheduler-on-event.rsc) and [original collection](collection.json) remain historical evidence of the gap. The current source is [observer-v2.rsc](observer-v2.rsc); the old five-missing-members description is not current scope.

## Problem, decision and dependencies

A log being recent was insufficient: its hardcoded port list missed newer topology. Adding five static names would fix today but repeat the maintenance problem after another bond change. The native routine now unions its original critical-port set with Ethernet members read from the configured bonds, deduplicates the result and refuses an unexpected scope larger than 64 ports. It publishes port count, observer version and native bond membership in the same attributed health message.

The controller parses that bounded evidence before reporting health. Duplicate ports/membership, inconsistent counts, missing required metadata, wrong version, stale/future/invalid time and missing known bond evidence cannot pass. Configured members with carrier down degrade the result. Unused non-bond links do not masquerade as a failed storage bundle. Native bond membership changes update the reported expected counts; the two known service labels still depend on their established bond names.

This is Ethernet observation. It does not inspect LACP collecting/distributing state or prove application throughput. The existing NAS/switch bond observations and storage consumers remain separate checks. No forwarding, VLAN, firewall, authentication, service-listening or firmware configuration changed. The five-minute switch and controller schedules remain unchanged.

## Source and execution ownership

| File | Target / responsibility |
|---|---|
| observer-v2.rsc | RelayX's existing `daemon-relayx-health` scheduler `on-event`; reads physical interfaces/bonds, keeps in-memory baseline and emits health/transition/error/resource logs |
| configure_switch.py | Administrative workstation; standard-library pinned-SSH inspect/upgrade of this exact existing scheduler only; no private operations helper dependency |
| bootstrap-disabled.rsc | Fresh-scheduler template; refuses an existing name and creates only a disabled scheduler; native parse passed, fresh import/activation was not executed |
| switch-config.example.json | Private-input schema for verified SSH target, identity/known-host paths, expected source digest and protected checkpoint directory |
| relayx_health_evidence.py | CTRL `/usr/local/lib/daemon/relayx_health_evidence.py`; bounded membership/freshness parser, no network calls or mutation |
| test_relayx_health_evidence.py | Thirteen offline acceptance tests, including actual indexed syslog control-suffix representation |
| install_consumer.py | CTRL exact-baseline upgrade; tests/checkpoints and patches only the existing collector's RelayX interpretation; capture-loss/canary behavior preserved |
| defense_health.py.in | Complete current deployed collector with three explicit role-address placeholders; exact private rendering reproduces its deployed SHA-256 |
| render_collector.py | Offline/private renderer; validates fixed role schema, private IPv4 and Python syntax, creates a new mode-0700 output only; installs/executes nothing |
| collector-values.example.json | Private role-value schema; no SSH keys, credentials or addresses included |
| daemon-defense-health.service / .timer | Actual native controller definitions; root oneshot, bounded timeout/resource priority and five-minute collection |

The original native body compares link/rate transitions and numeric counter increases, logs sustained CPU/memory/flash pressure and maintains global baselines in memory. Baselines reset after switch reboot; newly discovered ports establish a baseline before claiming a transition. No per-cycle flash state file is written.

## Prerequisites and tested platform

- RelayX: observed RouterOS 7.24.2 stable. This change does not patch firmware or claim that version is free of advisories. Manual maintenance remains separate.
- CTRL: Debian 13 and Python 3.13.5 at verification; Python standard library, systemd and existing root-owned paths. The UI/API/environment model already consume defense-health evidence.
- Operator transport: installed OpenSSH, existing authorized switch account, independently verified pinned host keys, protected private key/agent and explicit management target. Do not grant new broad account rights just to run the tool.
- Existing RelayX logging transport, LOG source identity/receiver and searchable Security Onion `logs-*` with `log.syslog.hostname=RelayX`. No sender/receiver certificate or logging destination changed here.
- Existing authorized CTRL-to-Argus SSH, Argus `so-elasticsearch-query`, `/opt/so/log/suricata/stats.log`, `/nsm`, and the scoped detection canary SID 9900113. The full collector retains those existing checks; absent prerequisites must fail visibly.
- The known native bond names are `bond-caladan` and `bond-forge02`. Names, consumers and dashboard labels must be reconciled together if renamed.

No packages were installed, interfaces disconnected, guests stopped, service/timer restarted or firmware upgraded in this change.

## Upgrade an existing switch observer

Copy the reviewed component directory into the authorized administrative workspace. Keep these files together. Run offline checks first:

```sh
python3 -B test_relayx_health_evidence.py
python3 configure_switch.py --help
```

Create a private mode-0600 JSON file from `switch-config.example.json`. Fill the existing verified target and absolute key/known-host/checkpoint paths. The expected digest must come from an authenticated live observation; the historical original digest and current candidate are recorded in the receipts, but neither authorizes overwriting a different current source. Never disable host-key verification or replace the pin with an unverified scan.

```sh
chmod 600 /root/relayx-health.private.json
python3 configure_switch.py /root/relayx-health.private.json
# Review the live/candidate digest and native-parse result before applying.
python3 configure_switch.py /root/relayx-health.private.json --apply
```

The default is preview. If already current, even `--apply` returns `ALREADY_CURRENT` without mutation; that path passed against the deployed switch. A change requires one existing enabled five-minute scheduler and exact expected source. The tool checks native parsing without running the body, saves a protected checkpoint, changes only `on-event`, verifies the body/settings and compares bond, bridge/VLAN, input-filter and management-service configuration. Failure attempts to restore only the prior body if this candidate is still current. An SSH timeout is not proof no change occurred: inspect actual source before retrying.

An apply result is not indexing acceptance. Wait for normal native runs and follow the acceptance section below. The deployment kept other schedulers unchanged and verified fresh management access.

## Fresh native scheduler inputs

`bootstrap-disabled.rsc` contains the full reviewed event body and native creation command, not a reference to an unpublished script. It uses the observed `read,write,test` policy, five-minute interval and startup trigger, but leaves the entry disabled. It refuses a duplicate name. Transfer/import it only through an existing authorized native management path:

```text
/import file-name=bootstrap-disabled.rsc
/system scheduler print detail where name="daemon-relayx-health"
```

Inspect source, execution identity, policy, disabled state and logging prerequisites before deliberately enabling:

```text
/system scheduler enable [find where name="daemon-relayx-health"]
```

The template passed native parse-only validation on the installed RouterOS. Fresh creation/activation and a clean switch rebuild were not executed or accepted. Creating an equivalent scheduler may require different existing account permissions than updating this deployed entry; do not expand the restricted operations account automatically. The root trust, native VLAN/management and authenticated logging bootstrap are external prerequisites, not silently supplied by this file.

## Upgrade the existing controller consumer

Copy `install_consumer.py`, the helper and its tests together onto CTRL. The installer requires the exact recorded prechange collector SHA-256 and refuses an existing unrelated helper. It preserves root ownership/mode, checkpoints the full original, runs tests and syntax/import checks, and installs helper before replacing its consumer atomically. It changes no unit or timer.

```sh
sudo python3 install_consumer.py
systemctl status daemon-defense-health.timer --no-pager
systemctl show daemon-defense-health.service -p Result -p ExecMainStatus
```

Do not run this exact-baseline installer on the already updated deployment or blindly change its expected digest after unrelated work. Use the full template route below for a separately reviewed reconstruction. The running native schedule, not a browser visit, produces the next receipt.

## Reconstruct the complete controller collector

The template is the actual current collector, including existing capture-history and canary behavior. Create a private mode-0600 role-values file using the example. The renderer accepts only verified private IPv4 management-role values and creates a new output without overwriting an existing path:

```sh
chmod 600 /root/defense-health-values.private.json
python3 render_collector.py /root/defense-health-values.private.json --output /root/daemon-defense-health.rendered
```

At collection, private rendering matched the deployed source digest exactly. This proves source/template fidelity, not a clean-environment installation. Before installing, satisfy every prerequisite above, retain the existing collector/units/helper/state privately, and stop if another installed version or consumer differs. On a reviewed replacement controller:

```sh
sudo install -d -m 0755 /usr/local/lib/daemon /opt/daemon/state/phoenix
sudo install -m 0644 relayx_health_evidence.py /usr/local/lib/daemon/relayx_health_evidence.py
sudo install -m 0755 /root/daemon-defense-health.rendered /usr/local/sbin/daemon-defense-health
sudo install -m 0644 daemon-defense-health.service daemon-defense-health.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/daemon-defense-health.service /etc/systemd/system/daemon-defense-health.timer
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-defense-health.timer
```

Enabling on a new controller can eventually emit the existing benign canary if no current canary state exists; the full collector is not purely read-only. Review that explicit exercise before activation. This reconstruction sequence was not executed on a clean controller. It does not create SO/LOG services, the canary rule, SSH authorization, CA trust or the complete Phoenix application. Do not fake those prerequisites or create a successful receipt to bypass them.

## Acceptance and visible result

1. Verify the native scheduler's source digest, enabled five-minute interval and `read,write,test` policy. Record a rising native run count after deployment without manually running the body.
2. Verify newly indexed attributed messages with observer version 2, consistent port count and both native bond membership fields. Old or incomplete messages cannot establish current health.
3. Inspect `/opt/daemon/state/phoenix/defense-health-current.json`: `relay_health` must contain current version, port count, membership and parser state; the `relay` check must agree. Existing capture and canary results remain independent.
4. In authenticated Phoenix open **Operate → Traffic paths → Detection and switch health → RelayX health logging**. Expand the detail and verify native count, both groups, carrier counts and timestamp. The existing `/api/v1/environment` model supplies the displayed detail.
5. Check desktop and mobile bounds, no JavaScript errors, and that the detail stays open when resizing. Do not capture a full page that includes unrelated sensitive fields.

Deployment observed multiple automatic native runs, matching current source, indexed fourteen-port messages, Caladan 4/4 and Forge-02 2/2 with all six carriers up, fresh controller interpretation and the actual displayed detail. The syslog path represents a terminal CR/LF as `#015`/`#012`; the parser strips only that terminal representation before membership validation. Thirteen tests cover the boundary and failure cases. Other capture-loss warnings were retained.

## Stop, rollback and recovery

Stop on changed source hash, missing/duplicate scheduler, unexpected schedule/settings, uncertain pinned identity, source/port mismatch, missing bond evidence, stale timestamps or failed delivery. Do not change forwarding, disable logging validation or mark health passed to complete this integration.

For a future switch-tool apply, use its protected checkpoint only while the expected candidate remains current and the recorded target/settings still match:

```sh
python3 configure_switch.py /root/relayx-health.private.json --rollback /root/protected-checkpoints/ACTUAL-CHECKPOINT/checkpoint.json
python3 configure_switch.py /root/relayx-health.private.json --rollback /root/protected-checkpoints/ACTUAL-CHECKPOINT/checkpoint.json --apply
```

Rollback restores only the prior event body; it does not restore an old full switch export or cancel subsequent unrelated changes. The deployed initial transition used an equivalent private operations checkpoint, not the later standalone tool's format. Preserve that original checkpoint for its corresponding rollback. Never rename one checkpoint format to bypass validation.

For the controller upgrade, inspect the protected `receipt.json` and `daemon-defense-health.before` in the installer-reported checkpoint. Require the current collector/helper hashes still match that receipt before replacing files. Restore the checkpointed collector first, then retire only this helper if no consumers remain. Keep the native schedule and capture history. A later helper-only encoding fix has its own private checkpoint; restoring it would reintroduce the known interpretation bug. No service restart is needed for a future oneshot run to load restored source. Reaccept source-to-index and visible evidence after rollback.

## Remaining reconstruction limits

The observer upgrade, current indexed/visible result, standalone tool's idempotent path and template fidelity are accepted. Fresh scheduler creation, clean controller installation, endpoint-loss/failover tests and whole-environment rebuild are not. Native management/VLAN/logging/PKI bootstrap and the complete underlying SO/Phoenix installation remain outside this component. RouterOS firmware assessment and sustained Argus capture-loss remediation remain pending separately. [Current status](../../docs/CURRENT-STATUS.md), [rebuild contract](../../docs/REBUILD-CONTRACT.md).

RouterOS array iteration, parsing and scheduler permission semantics were checked against [MikroTik's scripting documentation](https://help.mikrotik.com/docs/spaces/ROS/pages/47579229/Scripting); installed-native preflight and measured acceptance determine this component's result.
