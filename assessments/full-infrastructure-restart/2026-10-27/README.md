# Staged network reboot — October 27

> **Current recovery correction:** The original morning sequence stopped; later kernel boot evidence shows Forge-01 and the controller restarted that afternoon. Enabled timers then reactivated despite the old receipt calling them held. [Persistent hold enforcement, exact source, commands, tests and bounded acceptance](PERSISTENT-HOLDS.md) supersedes that enforcement claim. Full reboot acceptance remains incomplete.

The **October 27, 2026, 08:15 America/New_York (12:15 UTC)** restart started, verified four physical-system boots, and stopped when Forge-02's management path did not return. Forge-01 and its remaining guests were not rebooted. Full acceptance is incomplete. The preparation receipt below remains a dated historical snapshot, not a claim that the whole reboot passed.

The scope is Cerberus, RelayX, Arrakis, Caladan, Forge-02, Forge-01 and the eleven guests already running on Forge-01. Forge-02 is empty. Powered-off guests remain off. User devices and ISP equipment are outside this operation. Wi-Fi Internet and WireGuard temporarily disconnect when the network appliances reboot. Their configuration is preserved.

## What runs and why

1. The system timer starts the coordinator as the operations user, using its existing unlocked SSH agent. A five-minute execution window and durable one-attempt marker prevent an unexpected late or repeated reboot. The timer disables itself before execution; it is not persistent across a missed deadline.
2. Read-only preflight requires RelayX reboot permission, two available compute nodes with three quorum votes, no active Proxmox task, the exact running inventory, local boot/EFI disks, enabled guest autoboot, healthy/unlocked NAS pools, stored native unlock records and no NAS jobs. It also checks firewall DNS, packet filtering, WireGuard interfaces and absence of a firmware update.
3. Scheduled backup/update work and storage consumers are paused. The three media guests stop gracefully before their host filesystem shares are unmounted. VM disks and virtiofs shares are classified separately. Unexpected filesystem consumers or shared VM disks stop the plan. LOG retains local ingestion while its NAS archive mount is disconnected.
4. Cerberus and RelayX reboot in turn. Each must return before the next stage. NAS systems then reboot individually. Changed boot evidence, ONLINE pools, unlocked datasets and restored quorum are required before storage consumers resume.
5. Empty Forge-02 reboots first. The final Forge-01 worker gracefully stops the eleven guests, keeping the controller and operations VM until last, then reboots the host. It never force-stops a guest. A failed shutdown attempts guest/schedule restoration and records failures.
6. Native boot and controller service verifiers survive the operations VM shutting down. They check the original guest set, required mounts, quorum, trusted Phoenix/CA HTTPS and DNS, required application units, Plex identity HTTP, Security Onion running-container health, activation of already installed media kernels, and fresh available telemetry. Wazuh uses its existing fixed read-only SSH probe; general guest execution remains disabled. Git adds a native guest-agent service check to its listener check.

Running guests alone cannot produce application success. Known integrity differences and packet-capture loss remain separate findings. These checks do not establish TV playback, an external client's WireGuard path, authenticated application use, complete detection ingestion or backup-restore recovery.

## Source and prerequisites

| File | Role |
| --- | --- |
| [coordinator.py](coordinator.py) | Permission, inventory, storage and quorum gates; ordered reboot; checkpoints; final handoff supervision |
| [forge_restart.py](forge_restart.py) | No-force guest shutdown, host reboot, abort restoration and persistent host acceptance |
| [application_acceptance.py](application_acceptance.py) | Bounded post-boot checks, Phoenix task/result updates and successful timer retirement |
| [units](units/) | Exact deployed unit structure; address-bearing units are explicit templates |
| [application-config.json.in](application-config.json.in) | Actual non-secret configuration structure with address/DNS placeholders |
| [bootstrap](bootstrap/) | Sanitized transport and native NAS-helper implementation used by this operation |
| [SOURCE-INDEX.json](SOURCE-INDEX.json) | Mapping to operations-source locations |
| [verification.json](verification.json) | Dated preparation, actual partial outcome and bounded recovery verification |

The verified platform is Debian 13/Python 3.13 on controller/operations hosts, Proxmox VE 9.2 on both Forge hosts, TrueNAS 25.10.7, RouterOS 7.24.2 and OPNsense 26.7.6_3. No CPU/RAM allocation or firmware change is included. Reuse the running infrastructure and its documented storage mounts, protected identities and independently verified SSH host pins. No identity, private key, unlock key, token or password is supplied by this package.

The coordinator imports the established operations transports, `relayx-onion/switch.py` and `environment-restart-20261020/restart_nas.py`. The dated helper path is a dependency, not evidence that a migration is still running. Bootstrap files retain the code used by this workflow. The logging transport is an imported-function subset; its unused unrestricted Wazuh-shell branch is deliberately unavailable. Switch/NAS helpers omit their unrelated standalone execution entry points. These subsets are not replacements for the full operational tools.

## Build inputs and deployment order

This is a **dated, site-dependent operation**, not an unattended installer for a new lab. The workers and units were deployed and inspected. A fresh machine rebuild or consolidated bootstrap from these templates has not been executed. Protected authentication/bootstrap, existing Phoenix APIs, current mounts, the Arrakis quorum witness, and native guest startup policies are prerequisites.

1. Copy `site.json.example` to a private file, mode `0600`, and fill its explicit address/DNS placeholders inside the lab. Render templates without performing any operation:

   ```sh
   chmod 600 /protected/site.json
   python3 render.py /protected/site.json /protected/reboot-rendered
   python3 -B -m unittest discover -s . -p 'test_*.py' -v
   ```

2. Place rendered transport files at their indexed paths under `/home/operator/daemon-ops`, preserving the existing protected authentication and known-hosts files. Place this operation's three workers under `environment-restart-20261027/`. Do not overwrite established full transport modules with the publication subsets. On a new environment, review the import subset against the existing source before installing it.
3. On **Forge-01**, as root, prepare `/var/lib/daemon/environment-restart-20261027` mode `0700`; install `forge_restart.py` mode `0600`. Create `host-plan.json` containing the current `/proc/sys/kernel/random/boot_id`, the explicit `EXPECTED` guest list and the protected controller address as `controller`. Create `host-status.json` with `{"state":"SCHEDULED_NOT_EXECUTED"}`. Install the supplied host-verifier unit:

   ```sh
   install -d -m 0700 /var/lib/daemon/environment-restart-20261027
   install -m 0600 forge_restart.py /var/lib/daemon/environment-restart-20261027/forge_restart.py
   install -m 0644 units/daemon-full-environment-boot-verify-20261027.service /etc/systemd/system/
   systemd-analyze verify /etc/systemd/system/daemon-full-environment-boot-verify-20261027.service
   systemctl disable daemon-environment-boot-verify.service
   systemctl daemon-reload
   systemctl enable daemon-full-environment-boot-verify-20261027.service
   ```

   Create the host plan before enabling the verifier, using the private rendered site input:

   ```sh
   python3 - /protected/site.json <<'PY'
   import ast,json,pathlib,sys
   b=pathlib.Path('/var/lib/daemon/environment-restart-20261027')
   tree=ast.parse((b/'forge_restart.py').read_text())
   expected=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='EXPECTED' for x in n.targets))
   site=json.loads(pathlib.Path(sys.argv[1]).read_text())
   values={'host-plan.json':{'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'expected':sorted(expected),'controller':site['CTRL_ADDRESS']},'host-status.json':{'state':'SCHEDULED_NOT_EXECUTED'}}
   for name,value in values.items():
       p=b/name
       with p.open('x') as stream:stream.write(json.dumps(value))
       p.chmod(0o600)
   PY
   ```

   Record previous unit enablement before retiring the older exercise verifier. The coordinator refreshes this new host plan immediately before the final handoff. Preserve any existing checkpoint; never erase an attempted run to make it reusable.
4. On **CTRL-01**, as root, install `application_acceptance.py` and rendered `config.json` under the same private state directory, mode `0600`. Install both supplied service-verification units. Its `task_title` must identify the existing Phoenix work-queue item for this operation. Retire the older exercise timer and enable the new guarded one:

   ```sh
   install -d -m 0700 /var/lib/daemon/environment-restart-20261027
   install -m 0600 application_acceptance.py /var/lib/daemon/environment-restart-20261027/
   install -m 0600 /protected/reboot-rendered/application-config.json /var/lib/daemon/environment-restart-20261027/config.json
   install -m 0644 units/daemon-full-environment-service-verify-20261027.service units/daemon-full-environment-service-verify-20261027.timer /etc/systemd/system/
   systemd-analyze verify /etc/systemd/system/daemon-full-environment-service-verify-20261027.service /etc/systemd/system/daemon-full-environment-service-verify-20261027.timer
   systemctl disable --now daemon-environment-service-verify.timer
   systemctl daemon-reload
   systemctl enable --now daemon-full-environment-service-verify-20261027.timer
   ```

   The timer performs no acceptance publication until the coordinator has written final-handoff evidence. Interrupted checks retry. Successful acceptance updates the task, enterprise record and Security Improvements, then disables this exercise-specific timer.
5. On **daemon-ops**, as root, install the rendered scheduler service, its one-time calendar timer, and the retained preflight unit under `/etc/systemd/system`. Keep the operations directory private and the existing agent unlocked. Validate without executing the restart:

   ```sh
   install -m 0644 /protected/reboot-rendered/units/daemon-full-reboot-20261027.service /protected/reboot-rendered/units/daemon-full-reboot-final-preflight-20261027.service units/daemon-full-reboot-20261027.timer /etc/systemd/system/
   systemd-analyze verify /etc/systemd/system/daemon-full-reboot-20261027.service /etc/systemd/system/daemon-full-reboot-20261027.timer /etc/systemd/system/daemon-full-reboot-final-preflight-20261027.service
   systemctl daemon-reload
   systemctl start daemon-full-reboot-final-preflight-20261027.service
   systemctl show daemon-full-reboot-final-preflight-20261027.service -p Result -p ExecMainStatus -p SubState
   systemd-analyze calendar '2026-10-27 12:15:00 UTC'
   ```

   Required result: `Result=success`, `ExecMainStatus=0`, `SubState=exited`, and the exact requested next time. A missing permission, unlocked-agent failure, changed inventory, busy storage or failed safety gate is a stop condition. No force action or permission bypass is an alternative.
6. Only after those checks and explicit reboot authorization, arm:

   ```sh
   systemctl enable --now daemon-full-reboot-20261027.timer
   systemctl show daemon-full-reboot-20261027.timer -p ActiveState -p NextElapseUSecRealtime
   ```

The coordinator's `START_AT`, timer calendar, namespaces and explicit inventory belong to this date. After it passes, do not reuse this job by starting it manually. A future exercise needs a newly reviewed date/namespace, current inventory and preflight.

## Acceptance and failure handling

The native retirement fixture executed as the operations user and successfully left its own timer disabled/inactive. Twenty-eight isolated tests cover parser formats, permission-list handling, early/late rejection, shutdown/restoration, virtiofs versus disk dependencies, missing boot evidence, stale proof, cluster/kernel/HTTPS/freshness failures and restricted-probe rejection. Three additional template-rendering tests validate configuration keys, input rejection and syntax without reaching the lab.

After execution, inspect:

```sh
# Forge-01
systemctl status daemon-full-environment-boot-verify-20261027.service
# Controller
systemctl status daemon-full-environment-service-verify-20261027.service
# Operations host
systemctl status daemon-full-reboot-20261027.timer
```

Private receipts are `host-status.json` on Forge and `application-result.json` on CTRL under `/var/lib/daemon/environment-restart-20261027/`. Phoenix displays the task and Security Improvements; the current receipt remains `/opt/daemon/state/phoenix/environment-restart-current.json`. `PASS_BOUNDED_SERVICE_ACCEPTANCE` is meaningful only within its stated scope. A deadline failure remains visible and is not converted to success by editing status files.

Before execution, cancel with `systemctl disable --now daemon-full-reboot-20261027.timer`. **Do not stop a coordinator already quiescing storage.** Let its guarded restoration run. If NAS unlock or quorum fails, consumers remain held instead of forcing unmounts, reducing quorum requirements or substituting old data. Physical boot failure requires console/independent management access. Existing datasets, credentials, backups and network policy are not rewritten by this operation.

To retire this exercise before execution, disable its timer and new verifiers, then restore older verifier enablement only if the protected previous-unit-state checkpoints say they were enabled. Retain attempted-run checkpoints. Removing these optional verifiers does not undo storage encryption or a completed reboot.


## Actual outcome and recovery — October 27

Cerberus returned at 08:18 Eastern, RelayX at 08:19, Arrakis at 08:25 and Caladan at 08:33. Their changed-boot/readiness checks passed. Forge-02's restart was requested at 08:33; its management path and the third vote did not return before the twenty-minute deadline. The final Forge-01 handoff was never reached. No quorum requirement was lowered, guest forced off or repeat network reboot initiated.

The operator has clarified that they are away without physical access. Earlier console-prompt information does not establish the current boot stage, which remains unverified. SSH and the web interface are unavailable from three authorized management origins, with failed neighbor resolution. Both physical links are up; the switch selects one fallback member despite a defaulted LACP partner. Its saved management address, automatic VLAN interface and bond declarations are present in the encrypted configuration backup. These observations narrow the failure to the host management path; they do not establish a specific driver, credential or interface-startup cause. No authenticated console session is available yet.

Forge-01 and the Arrakis witness retain quorum with two votes. Both NAS systems are ONLINE/unlocked. Twelve current configured application checks pass. The three media guests, which restarted after NAS reconnection, run their already installed newer kernels. This is availability evidence within the documented probes, not full reboot, playback or security acceptance.

### Restore automation without hiding the failed boot

The original error cleanup incorrectly required all three votes even to restore backup schedules on the healthy host. [resume_automation.py](resume_automation.py) separates safe schedule restoration from installation readiness:

- Existing quorum, healthy/unlocked NAS systems, original mount-source identities and the original running guest inventory are required before restoration.
- Only unit names in the original per-host checkpoint and explicit allowlist can start. A subsequently disabled unit stays disabled.
- Ten original backup/archive/metadata timers were restored. Five installation/offline-host backup timers remain held. Forge-02's own checkpoint is inspected only after it becomes reachable.
- Both compute nodes, three votes, strict existing SSH trust, Forge-02 core PVE services, a clean package audit and valid SSH configuration are required before the remaining original schedules resume. The native update workers retain their own stricter checks.
- A system timer retries every two minutes, writes durable per-host before/result receipts and publishes a bounded Phoenix recovery record. It never reboots, changes credentials, rewrites network policy, reduces quorum or starts a guest. On completion it retires its trigger. A changed inventory or unavailable dependency holds the action.

Ten [recovery tests](test_resume_automation.py) pass, in addition to the original 31 workflow/template tests. The first live recovery restored ten timers; the native periodic invocation independently returned the same ten-restored/five-held state. The full-readiness release/return-record path has not been exercised against production while Forge-02 is unavailable; its policy gates are covered by isolated tests. Original STOP/started/boot receipts remain unchanged. Phoenix now records a partial restart and a specific Forge-02 recovery task rather than stale scheduled-only text.

Install the recovery worker in the existing operations directory; render the additional [service template](units/daemon-reboot-schedule-recovery-20261027.service.in) through the same private site input. As root on daemon-ops:

```sh
install -m 0600 resume_automation.py /home/operator/daemon-ops/environment-restart-20261027/resume_automation.py
install -m 0644 /protected/reboot-rendered/units/daemon-reboot-schedule-recovery-20261027.service units/daemon-reboot-schedule-recovery-20261027.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/daemon-reboot-schedule-recovery-20261027.service /etc/systemd/system/daemon-reboot-schedule-recovery-20261027.timer
systemctl daemon-reload
systemctl enable --now daemon-reboot-schedule-recovery-20261027.timer
systemctl show daemon-reboot-schedule-recovery-20261027.service -p Result -p ExecMainStatus
```

Private runtime receipt: `automation-recovery.json` beside the operations worker. Phoenix receives `environment-restart-recovery-current.json`; the existing Work Queue, enterprise record and Security Improvements state the actual partial outcome. To retire only this optional recovery watcher, disable its timer; this does not undo schedules already restored or reset failed reboot evidence. Do not remove a hold or mark full acceptance merely to raise a dashboard score.

Remote fallback checks found no SSH/web response at the current or previous management address, no SSH listener at link-local addresses derived from eight recorded physical NICs, and no response from the historical independent-management address. The historical endpoint was subsequently identified as Caladan's controller, not Forge-02's. No protected Forge-02 independent-management credential profile was found. These bounded checks do not establish that no other management endpoint exists. No switch-policy, credential or additional reboot change was made.


## Missing LACP negotiation: bounded remote diagnosis

Both Forge-02 links negotiated 1 Gbps full duplex. The member monitor reported a defaulted partner (`F`) and no collecting/distributing flags (`C`/`D`); no partner system ID was received. A selected member and physical carrier therefore do not establish a working LACP bundle. RelayX had no bridge filters or hardware switch ACLs, and management VLAN membership was present.

Two isolated alternatives were tried on one host port: untagged management access, then standalone tagged management access outside the failed bond. The tagged port was verified forwarding and learning. Neither restored a learned host identity, a DHCP lease or known-address SSH/web access. Targeted wake packets and one-at-a-time physical-link renegotiation also failed to restore management. Link-local multicast discovery produced other responders, but none matched Forge-02's existing trusted SSH identity. Four standard management-controller discovery queries produced no response; no credential guesses or authentication bypass were attempted.

The DHCP client previously treated as a possible independent-management endpoint was positively matched to Caladan's local IPMI interface through its read-only API. It is not evidence of a Forge-02 address change. Selective review of the encrypted preboot archive found the expected static management declaration, automatic bond/bridge/VLAN declarations, and only the failed 10 Gb driver disabled among the network drivers reviewed. External interface includes were declared but their files were not in that archive; the review is therefore incomplete. The live host boot stage, loaded drivers and exact cause remain unverified.

All temporary bridge/VLAN/bond edits were restored, both original ports are enabled, the completion hold is removed, and the independent native rollback timer completed successfully and disabled itself. Forge-01 and its witness retain quorum; NAS readiness and original mount identities still pass. **Forge-02 was not recovered.** The evidence points toward host boot/NIC/bond initialization, but does not prove a particular kernel, driver or hardware fault.

### Actual diagnostic implementation and safeguards

[forge02_port_recovery.py](forge02_port_recovery.py) is the latest, site-dependent tagged-port and link-renegotiation helper. It retains the original bond, selected VLAN members and administrative states, rejects unexpected scope or concurrent edits, admits only management traffic on the temporary path, and preserves unrelated VLAN additions during rollback. [Eleven tests](test_forge02_port_recovery.py) exercise foreign-edit rejection, unavailable/expired rollback gates, delayed hardware membership, failed restoration and idempotent native retries. Together with ten schedule-recovery tests and the original 31 tests, **52 isolated tests pass**. They do not establish live boot recovery.

The original untagged trial encountered an early membership assertion; a subsequent independent read showed the intended management-only scope, and its native deadline restored the configuration. The latest helper polls for hardware membership instead of treating immediate programming latency as a result. Later checkpoint/mutation-order hardening is covered by isolated tests; a fresh deployment of the latest helper has not been exercised end to end.

The additional hold in `resume_automation.py` prevents automatic schedule release or a completed recovery record while a temporary switch path is in use. Original STOP evidence and full-reboot acceptance remain unchanged.

### Install and run only with current authorization

This helper is fixed to the documented offline host, ports and management VLAN. It requires the established protected switch transport, verified SSH identities, the original private operation directory, and an independently authorized root deployment path. Review the current physical mapping and dependencies before use. It is not a general-purpose network installer. Stop if the host has active workloads, the checkpoint differs, the deadline is too close, or rollback cannot be verified.

Install the helper at its existing operations path with owner/group `operator` and mode `0600`. Install the [exact system rollback service](units/daemon-forge02-port-recovery-20261027.service) as root:

```sh
install -o operator -g operator -m 0600 forge02_port_recovery.py /home/operator/daemon-ops/environment-restart-20261027/forge02_port_recovery.py
install -m 0644 units/daemon-forge02-port-recovery-20261027.service /etc/systemd/system/
runuser -u operator -- python3 /home/operator/daemon-ops/environment-restart-20261027/forge02_port_recovery.py prepare
```

After `prepare` has saved the original state and established the completion hold, generate a fresh private deadline and persistent system timer as root. Do not reuse an expired calendar or overlap trials:

```sh
python3 - <<'PYROOT'
import pathlib,pwd,datetime,json,os,subprocess
base=pathlib.Path('/home/operator/daemon-ops/environment-restart-20261027')
assert (base/'temporary-switch-recovery-active').exists()
assert subprocess.run(['systemctl','is-active','--quiet','daemon-forge02-port-recovery-20261027.timer']).returncode!=0
account=pwd.getpwnam('operator')
due=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=180)
p=base/'temporary-port-rollback-deadline.json'
p.write_text(json.dumps({'restore_at_utc':due.isoformat(),'system_scheduler':True}))
os.chown(p,account.pw_uid,account.pw_gid);p.chmod(0o600)
p=pathlib.Path('/etc/systemd/system/daemon-forge02-port-recovery-20261027.timer')
p.write_text('[Unit]\nDescription=Bounded Forge-02 diagnostic rollback\n[Timer]\nOnCalendar='+due.strftime('%Y-%m-%d %H:%M:%S UTC')+'\nPersistent=true\nAccuracySec=1s\n[Install]\nWantedBy=timers.target\n')
p.chmod(0o644)
subprocess.run(['systemd-analyze','verify',str(p),'/etc/systemd/system/daemon-forge02-port-recovery-20261027.service'],check=True)
subprocess.run(['systemctl','daemon-reload'],check=True)
subprocess.run(['systemctl','enable','--now',p.name],check=True)
PYROOT
```

Choose one operation as `operator` within that fresh deadline:

```sh
# Tagged management-only bypass on the selected port:
python3 /home/operator/daemon-ops/environment-restart-20261027/forge02_port_recovery.py apply
# Or one-at-a-time link renegotiation, under separate reviewed preparation:
python3 /home/operator/daemon-ops/environment-restart-20261027/forge02_port_recovery.py bounce
```

Observe the actual path and use existing pinned identities for any newly reachable host. The native job restores the original state independently of the interactive process. An early manual rollback is also available:

```sh
python3 /home/operator/daemon-ops/environment-restart-20261027/forge02_port_recovery.py rollback
systemctl show daemon-forge02-port-recovery-20261027.service -p Result -p ExecMainStatus
systemctl show daemon-forge02-port-recovery-20261027.timer -p ActiveState -p UnitFileState
```

Require original bond/VLAN membership and enabled-state verification, an absent temporary port and completion hold, `Result=success` and `ExecMainStatus=0`. After its deadline the timer must be inactive/disabled. A failed check retains the hold and checkpoint; do not manufacture a completed result or reset the checkpoint. Runtime artifacts remain private. No installer, firewall change, VPN change, expected-vote reduction, host power-cycle or forced guest shutdown is part of this helper.
