# Argus native configuration and administrative ownership

A native Salt recurse state was assigning its service account to `/usr/sbin`, not just to the files it supplied. Several native states repeated that pattern with different owners. The parent was owned by the Fleet service account with mode 0555. A directory owner can change that mode, so read-only mode alone did not protect the administrative directory. Other native helpers also retained service-account ownership.

The repair keeps administrative ownership with root while preserving the current vendor source, content, modes, requirements and readiness checks. It uses two small Salt renderers and per-state wrappers on the existing standalone system. It adds no agent, container or package. A native five-minute check verifies the installed policy and ownership without Phoenix or an assistant session.

[Source inventory and hashes](SOURCE-INDEX.json) · [Observed runtimes](platforms.json) · [Native results](verification.json) · [Argus](../../../docs/infrastructure/argus.md) · [Earlier scheduled-service repair](../service-reliability/README.md)

## What is deployed

| Component | Actual source | Function |
|---|---|---|
| Native source adapter | [daemon_vendor_source.py](daemon_vendor_source.py) | Read the current authoritative local/default SLS into a text stream on each render; preserve local customization precedence; reject unsupported environments, traversal, source escape, oversized templates or unexpected renderer language |
| Ownership renderer | [daemon_system_ownership.py](daemon_system_ownership.py) | Copy rendered data and set root user/group only for file recurse, managed and directory states targeting the canonical administrative tree; retain content, modes and graph requirements |
| Overlay activation | [stage_policy.py](stage_policy.py), [activate_ownership_policy.py](activate_ownership_policy.py) | Generate 20 tiny per-state headers, prepend the overlay while retaining all original file roots, keep the master's default renderer, verify native control and unchanged inspection start times; remove the new roots on failed acceptance |
| Reviewed metadata apply | [ownership_subset.py](ownership_subset.py), [reconcile_ownership.py](reconcile_ownership.py) | Select native administrative file states; require an idle engine, native ownership-only preview and complete results; compare all existing paths, hashes, types and modes before/after apply |
| Scheduled verification | [ownership_guard.py](ownership_guard.py), [service](daemon-argus-ownership-check.service), [timer](daemon-argus-ownership-check.timer) | Every five minutes with up to fifteen seconds jitter, check owned code/wrappers/root configuration and administrative metadata; repair only parent-directory UID/GID; fail on unexpected child or policy drift |
| Master startup budget | [exact drop-in](units/salt-master.service.d/80-daemon-boot-retry.conf), [upgrade](install_startup_budget.py) | Five-minute start deadline, thirty-second retry delay, three attempts within thirty minutes; upgrade the recorded owned policy without restarting a healthy master |

The original roots remain, in order: local customization, default vendor states, Fleet artifacts and NIDS rules. The overlay is prepended. All environment mappings are retained. Vendor bodies and licensing checks are not copied into the wrappers or modified. The source adapter's filesystem access is deliberately limited to the two authoritative SLS roots. Its output must be a readable text stream: plain text is interpreted as a filename by the installed Jinja pipeline. A native compile caught that contract error before any apply; the corrected reader and tests are the published version.

Remote highstate takes its default renderer from the master. A minion-only global renderer did not establish remote enforcement. The final approach retains the master's `jinja|yaml` default and uses explicit per-SLS pipelines. The minion's owned fragment loads the renderers and also protects direct local state rendering. The ownership transform is idempotent. It refuses mixed administrative/non-administrative `names` lists rather than broadening ownership changes.

This source adapter is accepted for the current single-node standalone. Activation requires exactly one accepted native grid key. Its local authoritative-source design is not an accepted distributed-grid bootstrap. Review source placement, synchronization and compatibility before enrolling additional grid nodes. New native namespaces or changed native renderer languages also need review; the guard does not silently rewrite vendor policy or declare unknown changes safe.

## Verified outcomes and limits

The corrected full native compile contains 1,927 states and 35 administrative file states; all 35 compile with root ownership. The targeted native preview and apply completed all 35 file states. Ownership changed on 193 paths. Hash/mode/type/path comparison across 667 entries confirmed that file content, modes, file types and the path set stayed unchanged.

One residual upgrade helper outside the current compiled graph also retained service-account ownership. Its existing digest and mode were checkpointed and checked before/after a separate UID/GID-only correction. That is an ownership restriction, not proof of the helper's provenance or a malware verdict. No legacy helper body is exported. The current native state graph is not a complete manifest of every historical installed file.

A later genuine native highstate had already succeeded after the current boot: 1,942 results true, none false/test-only, 31 recorded command executions with return code zero and six successful HTTP states. A single occurrence of “mock” was a file-path reference, not mocked execution. Raw cached output remains root-private; only counts, chronology and its digest are exported. This older full run is distinct from the new 1,927-state compilation and the 35-state apply. Do not add the counts together or call the new apply a full highstate.

Fresh native mine update passed. Only then, with matching native proof, the successful ownership apply and unchanged inspection container starts, were the superseded boot highstate/mine-update failed markers cleared. No failed systemd units remained at acceptance. No host/guest reboot or new full highstate was initiated. This does not validate the next cold boot, complete environment restart or offline host recovery.

The first native guard pass and a later automatic calendar tick both succeeded. The scheduled pass checked 666 children and made no repair. A service-account parent can be repaired to root without changing its mode. Unexpected child ownership is reported for native reconciliation instead of granting trust to unknown content. Unknown policy/code revisions fail rather than auto-overwrite. The guard has no network access, no service restart authority and no permission-changing content logic. Its native receipt is local; Phoenix carries the dated implementation/result record. A dedicated continuously polled ownership widget is not claimed.

Fifty-one isolated tests pass. Native acceptance additionally caught two API contract issues that isolated data tests alone missed: Jinja requires a readable stream, and `state.high` needs explicit long-form function entries to produce low states. Empty or error-list native returns are rejected. Activation now treats a temporary minion reconnect timeout as retryable inside a fixed deadline instead of immediately rolling back. Exhausted startup counters are cleared only during reviewed recovery, not on every timer tick.

## Prerequisites and deployment order

Observed: Oracle Linux Server 9.8; system Python 3.9.25; bundled Salt Python 3.10.19; Salt 3006.19. These are observations, not minimum hardware claims. Native Security Onion, the existing standalone identity, vendor source/pillar, inspection containers, storage/mount guards and protected native authentication must already be provisioned. No password, key, token or raw pillar is provided here. Native software installation and a clean full application bootstrap remain external prerequisites.

Run on the accepted standalone as root through its existing authorized management path. Keep native compiled data and previews on that host only: they can contain secrets. Never send their raw output to chat, Git, an exported log or an archive. Stop if native control is unhealthy, another mutating state is active, an existing policy is present, original source roots differ, more than one grid key is accepted, files changed unexpectedly or the native preview proposes content, mode, deletion, command or path changes.

Validate source/tests in this directory:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'
```

For a compatible prepared base without this policy, capture a private baseline and stage the exact sources:

```sh
sudo /opt/saltstack/salt/bin/python3.10 -B capture_lowstate.py baseline
sudo python3 stage_policy.py
sudo python3 install_startup_budget.py
```

The startup-budget upgrade expects the earlier owned retry drop-in published with the scheduled-service component. It refuses an unknown policy. For a fresh prepared host, install the provided exact drop-in root mode 0644 under its named directory, then daemon-reload and inspect the effective start/retry limits. Do not replace the main vendor unit.

Wait for native state activity to finish. Reload only minion control to load the staged adapters, allow its native reconnect, then activate the overlay:

```sh
sudo systemctl restart salt-minion.service
sudo salt --static --no-color --timeout=10 --out=json argus-01_standalone test.ping
python3 make_payload.py | sudo python3 activate_ownership_policy.py
```

Activation accepts only a true return from the known standalone. Its post-restart loop retries transient timeouts for a bounded two-minute acceptance interval. It preserves a private effective-roots checkpoint and rolls the new roots back on failure. The master restart is a control-plane operation; inspection containers must retain their recorded start times. Do not keep retrying a failed activation into a start-limit lockout.

Compile the enforced policy, keep the raw result private, and run the exact worker under the bundled runtime:

```sh
sudo /opt/saltstack/salt/bin/python3.10 -B capture_lowstate.py enforced
sudo install -m 0700 ownership_subset.py reconcile_ownership.py /var/lib/daemon/argus-native-reconcile-20261028/
sudo /opt/saltstack/salt/bin/python3.10 -B /var/lib/daemon/argus-native-reconcile-20261028/reconcile_ownership.py
```

The worker waits up to three minutes for idle state activity. Its private `reconcile-progress.json` must show `stage: accepted`, complete native file results and unchanged content/modes/types/paths. It removes graph requirements only for this narrowly selected prepared-base file pass, preserves ordering and rejects command gates or cleaning. It is not a generic native bootstrap. If the source no longer matches installed content, stop for review instead of relaxing the metadata-only validator.

After investigating any administrative metadata outside the current native graph, install the scheduled guard:

```sh
sudo python3 install_guard.py
systemctl is-active daemon-argus-ownership-check.timer
systemctl show daemon-argus-ownership-check.timer -p LastTriggerUSec -p NextElapseUSecRealtime
systemctl show daemon-argus-ownership-check.service -p Result -p ExecMainStatus
journalctl -u daemon-argus-ownership-check.service -n 10 --no-pager
```

The native guard receipt is `/var/lib/daemon/system-ownership/last-check.json`, root mode 0600. Read only its dated success, checked-count and repair fields for presentation. Observe a real later calendar tick before claiming unattended scheduling. A green timer alone proves neither its last job nor native control health. Do not weaken package-specific authentication-helper ownership just to force a global root-group score; unexpected metadata is a stop for package/native-policy review.

The reconstruction helpers and installers are provided for a compatible prepared base. The installed policy/worker underwent native acceptance using the equivalent reviewed collection/transport sequence. The complete from-zero sequence above has not been exercised on a disposable clean host; it is not a full Security Onion or environment rebuild acceptance claim.

## Operations, dependency checks and rollback

After a native update, confirm master default renderer and all original roots remain, compile current states privately, inspect administrative ownership, run the native guard and review actual native success separately from inventory or Fleet connectivity. The wrapper reads current vendor source; a version change is not a reason to reuse an old lowstate indefinitely. Preserve protected management access, inspection, native account policy and existing maintenance holds. The guard does not scan for malware or prove log/detection completeness. Packet-loss and broader security acceptance remain separate tasks.

For a failed guard, inspect the root-only receipt and human-readable journal. Missing/changed wrappers, renderer digests, native roots or child metadata require review; the guard deliberately does not overwrite them. A failed state preview/apply stays recorded. Native/raw results must remain private. Do not turn an empty result, a test-mode return or reset-failed into evidence of successful reconciliation.

For rollback, stop/disable only the new guard timer and wait for its oneshot to exit. Restore/remove the owned master roots fragment using the private prior-roots checkpoint; restart only native master control and require a real standalone ping. Restore the previous owned minion fragment, reload minion control when idle and accept its reconnect before removing the new renderer modules or overlay directory. Preserve vendor files, licenses, native identity/keys and private evidence. Keep root administrative ownership: restoring service-account ownership recreates the gap and is not a recommended policy rollback. If a different policy is needed, accept its alternative protection before resuming normal highstate.

The startup-budget checkpoint allows the earlier owned retry policy to be restored separately without a healthy-master restart. Do not repeatedly clear start limits or reboot inspection to conceal a control failure. Historical full-run proof and this targeted metadata pass remain dated evidence, not a promise that future upgrades or the next power failure have been accepted. Forge-02 and whole-environment restart acceptance remain open.
