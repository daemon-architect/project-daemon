# Automation observer: source and fresh installation

This reconstructs the existing controller's Enterprise scheduled-workflow observer. It supplies the actual worker, strict target/SSH contract, unchanged native units, pinned shared probe/classifier, fresh placement, a separate known-source upgrade, tests and rollback. It starts without copied health/history and adds no agent, listener or monitoring stack.

[Worker](autonomy_observer.py) · [Target contract](automation_targets.py) · [Fresh installer](install.py) · [Existing-source upgrade](upgrade_existing.py) · [Source pins](SOURCE-MANIFEST.json) · [Tests](test_provider.py) · [Dated evidence](verification.json)

## Scope, authority and dependencies

The deployed inventory has 12 registered Enterprise Linux systems. The observer checks registered requirements and enabled system timers, reads bounded native receipts and reports evidence. It never starts/stops services, powers guests, patches systems, clears findings or accepts integrity baselines. Appliances, user-session timers, cron, actual application functionality and restores have their own checks. The separately linked functional monitor verifies applications; process/schedule health is not a security certification.

Deploy the [base Phoenix controller](../../README.md) first if this output will feed Phoenix. Use Debian 13 amd64, system Python 3.13, systemd and OpenSSH client. Inspected remote Linux versions support the standalone probe; it requires Python 3.9 or newer and native systemd tools. The two existing QGA proxy targets additionally depend on an already-authorized Forge `qm guest exec` path and running guest agents. This installer does not create those privileges. Keep the [inventory/provider order](../../README.md#ordered-provider-work), [functional checks](../functional/README.md) and [independent supervision](../../../monitoring/collector-autonomy/README.md) distinct.

The current runtime dependencies are the canonical [probe](../../../monitoring/publisher-provenance/source/automation_probe.py) and [classifier](../../../monitoring/collector-autonomy/source/automation_outcomes.py); hashes are pinned in the source manifest. They are copied from Git during placement. Do not import a production Python directory or substitute a convenient old snapshot. Keep the full checkout available; this directory alone omits those explicit shared inputs.

Credentials and target inventory are local protected inputs, supplied separately. No key contents are read or copied by the installer. Every remote target now names its identity and host-key file. SSH ignores ambient configuration, agent identities, global host-key fallback, DNS host-key discovery and automatic key updates. Strict pinned-key validation remains. These client settings do not constrain a general root key at the server. Most existing connections retain their broad administrative authority and are used for fixed read-only code; only an independently provisioned forced-command key establishes a server-side command restriction. The current Wazuh path has that separate restriction. No password, authorized key or server authentication setting changed in the production migration.

## Inputs and output

| Input/result | Placement and boundary |
|---|---|
| Worker | `/usr/local/sbin/daemon-autonomy-observer`, root-owned code |
| Shared/current modules | `/usr/local/lib/daemon/{automation_targets,automation_probe,automation_outcomes}.py` |
| Target inventory | `/etc/daemon/autonomy-targets.json`, root-only; [template](targets.example.json) |
| Aggregate observation | `/opt/daemon/state/phoenix/automation-current.json`; retain the base API's existing directory/ACL read policy |
| Private bounded history/lock | `/var/lib/daemon/autonomy`, mode 0700; never seed from a prior controller |
| Native schedule | [Five-minute timer](daemon-autonomy-observer.timer), existing boot delay and jitter |
| Native sandbox | [Oneshot unit](daemon-autonomy-observer.service), 240-second deadline, 256 MiB, 50% CPU, read-only system/home and narrow writable state directories |

Target names are unique. Unit names and guest IDs are validated as data. Addresses are private IP literals, never shell fragments or unverified DNS replacements. Every remote connection needs an explicit protected regular root-owned key and known-hosts file. A forced probe cannot also be a QGA guest transport. Exceptions are bounded named timer records, not commands. Unknown fields, malformed types, unsafe source/credential metadata and unresolved template placeholders stop installation.

## Fresh controller installation

On a prepared controller with separately supplied trusted identities and pinned host keys, from the complete Git checkout:

```sh
set -e
python3 -B -m unittest discover -s implementations/phoenix-clean-install/providers/automation -p 'test_*.py'
cd implementations/phoenix-clean-install/providers/automation
umask 077
install -d -m 0700 /root/phoenix-provision
cp targets.example.json /root/phoenix-provision/autonomy-targets.json
chmod 0600 /root/phoenix-provision/autonomy-targets.json
```

Replace every placeholder and remove unused example rows through the protected provisioning process. Supply actual registered timers/services and approved guest IDs, not another site's copied inventory. Validate the current network path and server public keys through an authenticated channel. Do not populate trust blindly from an unauthenticated key scan or put private-key material in this JSON.

```sh
sudo python3 install.py --targets /root/phoenix-provision/autonomy-targets.json --reader-group phoenix-web
sudo systemd-analyze verify /etc/systemd/system/daemon-autonomy-observer.service /etc/systemd/system/daemon-autonomy-observer.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-autonomy-observer.service
sudo systemctl enable --now daemon-autonomy-observer.timer
systemctl show daemon-autonomy-observer.service -p Result -p ExecMainStatus
systemctl show daemon-autonomy-observer.timer -p ActiveState -p NextElapseUSecMonotonic
```

`phoenix-web` must already exist for that optional reader-group argument. It applies only to a newly created output directory; existing base permissions/ACLs remain unchanged. Omit it for a standalone root-only observer. The installer refuses existing observer/config/unit files or history, permits only exact protected shared module reuse and enables no service itself. Partial placement is not successful installation: preserve a bounded diagnostic and remove only this installation's owned files before retrying. Never remove an existing Phoenix data tree.

For an isolated component prefix, use `--prefix /var/lib/daemon/provider-proof/<OWNED_PREFIX>` with protected root-owned parents. Code and state resolve relative to the installed `usr/local/sbin` path. Units are rendered for that prefix but are not registered or enabled. Native prefix acceptance can run a bounded transient oneshot with the provided sandbox and only those two prefix state directories writable. The dated proof used actual native runs and current authorized probes. It is not a fresh OS or whole-environment build.

## Fixed-command receiver dependency

[The actual receiver](fixed_receiver.py) was recovered from the deployed Wazuh path. It accepts only `SSH_ORIGINAL_COMMAND=autonomy-probe`, reads `/etc/daemon/autonomy-probe.json` and invokes the installed fixed probe. Other requests exit 126 before reading the profile. [Profile template](probe-profile.example.json).

For a fresh receiving server, first provide the approved profile root-only and the dedicated observer public key through an existing authenticated administrative channel. From this directory, after source/test verification, these placements describe the current receiver contract:

```sh
set -e
test ! -e /usr/local/sbin/daemon-autonomy-probe
test ! -e /etc/daemon/autonomy-probe.json
test ! -L /usr/local/sbin/daemon-autonomy-probe
test ! -L /etc/daemon/autonomy-probe.json
test ! -L /usr/local/lib/daemon/automation_probe.py
install -d -m 0755 /usr/local/lib/daemon /usr/local/sbin /etc/daemon
# Stop if an existing shared probe differs from the pinned canonical source.
if test -e /usr/local/lib/daemon/automation_probe.py; then
    cmp ../../../monitoring/publisher-provenance/source/automation_probe.py /usr/local/lib/daemon/automation_probe.py
else
    install -m 0750 ../../../monitoring/publisher-provenance/source/automation_probe.py /usr/local/lib/daemon/automation_probe.py
fi
install -m 0750 fixed_receiver.py /usr/local/sbin/daemon-autonomy-probe
install -m 0600 /root/phoenix-provision/autonomy-probe.json /etc/daemon/autonomy-probe.json
SSH_ORIGINAL_COMMAND=autonomy-probe /usr/bin/python3 /usr/local/sbin/daemon-autonomy-probe
```

Under the existing protected authorized-key procedure, add a dedicated-key entry shaped as follows; replace the placeholders locally and preserve existing administrative entries:

```text
restrict,from="<APPROVED_CONTROLLER_ADDRESS_CIDR>",command="/usr/local/sbin/daemon-autonomy-probe" <DEDICATED_OBSERVER_SSH_PUBLIC_KEY>
```

The controller's matching `forced_probe:true` row uses the separately protected dedicated identity and known-hosts file. Confirm the exact command succeeds and unrelated commands fail before using the receiver. Do not change password policy or expose another listening service. Current Wazuh receiver/profile/authentication were not changed: its existing older probe hash and a successful read-only compatibility run of the current canonical probe are separately dated in evidence. A fresh receiving host's SSH-key enrollment was not exercised by this controller-prefix proof.

## Existing matching controller

The separate upgrader requires the recorded previous worker/config digests, unchanged probe/classifier/units, no pre-existing target-contract module, safe metadata and an idle current observation. It adds explicit references to the same existing identity/host keys, validates all targets, checkpoints worker/config, installs the helper, updates configuration and installs the worker last. The older worker tolerates the added fields. The normal timer loads the replacement; no service/timer restart or manager reload is needed.

```sh
sudo python3 upgrade_existing.py
```

Unknown sources or an active worker are stop conditions. Wait for the short active cycle; never kill it. Already-current source validates its dependencies/configuration and returns without changes. Never replace a guard digest to force an unreviewed installation.

## Continuity, durability and acceptance

The target remains 604,800 seconds (seven days). The preceding workflow must be healthy with an observation gap no greater than 900 seconds; `healthy_since` must be finite, positive and not newer than that observation. Invalid/missing history starts a new measurement at zero. A real workflow failure resets continuity. Boolean/nonfinite/stale probe clocks cannot become fresh evidence. Inventory names remain authoritative even if a remote response supplies another name. Retained integrity findings remain attention and separate from workflow health; none was cleared or accepted.

Observations/history use private unpredictable temporary files, fsync and atomic replacement. Symlink destinations fail; a file-sync failure preserves the previous value. This improves interrupted-write behavior but is not an independent backup. The existing history remains eight days/up to 2,500 entries of aggregate counts, not a full per-unit cause journal. Do not edit the counter or shorten the target to obtain a pass.

Twenty-nine tests cover actual source pins, explicit SSH/fixed-command boundaries, strict schemas and credential metadata without values, invalid clocks/history, seven-day thresholds, retained security findings, durable writes and fresh-placement stop behavior. The fresh-prefix native proof reached all 12 targets in two real runs, started with no history and preserved all 3 security findings. Production natural runs retained the exact prior `healthy_since`, unchanged scope, 0 workflow failures/unavailable and 39 functional passes. The native schedule and sandbox were unchanged. Details and limits are in [verification](verification.json).

Fresh-host controller/receiver bootstrap, full operational authority, isolated whole-environment rebuilding and seven-day acceptance remain unfinished. This completes source/commands for this component, not the [six-gate autonomy plan](../../../../docs/runbooks/autonomy-acceptance.md).

## Rollback and cleanup

For a failed fresh candidate, stop only its owned transient unit if it is still running, preserve bounded nonsecret diagnostics and remove only that owned prefix. Do not remove shared credential inputs or the production controller. The proof retains no copied credentials, enabled timer, port or VM.

For the live migration, the private checkpoint contains the old worker/config. Disable only `daemon-autonomy-observer.timer`, let its oneshot finish, and restore those two files as root:root, mode 0644 for the worker and 0600 for its configuration, matching the preserved deployment metadata. Verify the old worker digest 0864bfe2cde5dcb1d7890847f422a60e2d045047eb594d1af0245af66ab24d3e. Remove only the newly added target helper if it still matches this release and has no other consumer, then re-enable/start the timer. Keep current state/history and all security findings: rolling back source is not permission to reset evidence. The older source again uses its former implicit client identity behavior. Restore no unrelated SSH, firewall, API or credential configuration.
