# Cerberus restricted observation receiver

Current November 4 extension: the receiver now requires the [bounded Wi-Fi reader and explicit interface setting](../../wireless-assessment/README.md). Install that dependency before placing this rendered receiver. The older source/transport receipt remains dated historical evidence. The new extension was accepted through the existing forced minute path; it adds no listener, route, DHCP or firewall change. Missing Wi-Fi metadata is reported separately.


## Bounded native execution — November 4

The installed receiver now uses the actual [bounded command helper](observed_command.php), embedded byte-for-byte in the [PHP template](daemon-phoenix-observe.php.in). Each fixed native command has a three-second deadline, a one-second termination grace and a 196608-byte stdout limit. One monotonic fifteen-second command budget covers the observation; an expired budget starts no further commands. Native `/bin/timeout` owns the command process group. Stderr remains discarded. Client-supplied SSH commands still cannot select a command, target or parameter.

Excess output is discarded, not parsed as a successful partial result. A deadline/start/output failure makes the top-level observation unavailable with a fixed human-readable error. An ordinary optional command failure retains its former per-source failure semantics. A previously unavailable observation never becomes available merely because the limiter ran. This is bounded native-command execution; it does not establish a hard deadline for all PHP/XML/filesystem work. The existing controller's twenty-second SSH deadline and normal minute schedule are unchanged.

[Current native/deployed/consumer evidence](verification-bounds-20261104.json) supersedes the old unbounded-source result for current runtime. The older [source-recovery receipt](verification.json) remains dated historical evidence. The exact current template/settings renderer reproduces the installed source. No firewall/VPN/routing/configuration, key/authorization, application, power or service schedule changed. Phoenix remains R69.14; current records explain the execution policy and original open acceptance gates.

### Reproduce the finite native tests

Native prerequisites are the existing FreeBSD/OPNsense `/bin/timeout`, `/usr/local/bin/php` with `proc_open`, nonblocking streams and `hrtime`, plus existing Python 3.11+ for the CLI. No new package, listener, account or credential is installed. This CLI is deliberately platform-specific and refuses another OS instead of calling Linux timeout proof FreeBSD acceptance.

```sh
set -e
python3 -B -m unittest discover -s implementations/monitoring/cerberus-observer -p 'test_*.py'
# Run on the accepted FreeBSD/OPNsense host from the complete reviewed component:
/usr/local/bin/python3 -B implementations/monitoring/cerberus-observer/native_acceptance.py
```

The [native CLI](native_acceptance.py) verifies the exact helper/fixture source pins before copying them into an owned 0700 scratch directory. [Ten finite cases](fixture_cases.php) cover normal output and exit failure, exact/excess output, timeout, child-process-group termination, forced kill after grace, expired global budget/no command start, partial-observation unavailability and preservation of a prior unavailable state. Its outer fixture runner has its own twenty-second timeout and one-second kill grace. No production collector/application is stopped or failed, and the fixtures make no network requests. Even the child fixture itself is a finite four-second sleep. Successful source/scratch directories are removed; failed proof remains private and rejected.

Thirty-two local tests include the renderer's seventeen original cases and nine CLI/source-boundary regressions. Native test source ran before publication; its exact CLI/helper/fixture hashes are recorded and must match Git after publication. The initial candidate reader rejected a successful native run because it did not trim Monit summary lines. The reader was corrected; no Monit status was altered to manufacture a pass. Its owned rejected scratch directory is separately accounted for. Measured standalone samples were approximately 0.16 seconds for deadline/tree termination and 1.16 seconds for kill-after-grace; these are finite fixture observations, not a promised production outage SLA. The real candidate normal observation completed in about 1.8 seconds with all four required core checks and a ready current provider path.

### Known-source deployment and rollback

Fresh reconstruction uses the existing strict render/compare/syntax/placement procedure below, now with this bounded template. For the existing deployment, the previous source must match the recorded `6471d6cd41c5a4cc667989e433d4840e286085328e0e16932aa1b2185305b620`, root0700 and expected regular-file identity. Stop for unknown source, absent native timeout/PHP primitives, a failed native case, incomplete candidate data, any change to protected configuration/authorization or failed post-change scheduled delivery. Do not add privilege or weaken trust to make a proof pass.

The [known-source installer](install_bounded.py) performs the source/metadata/render/native-case/syntax/checkpoint gates and atomic file/directory-synced placement. It accepts only the recorded old source or returns no change for the exact already installed candidate. It never starts or reloads a service. From the complete reviewed component on the native host, with the existing root-private binding profile:

```sh
/usr/local/bin/python3 -B implementations/monitoring/cerberus-observer/install_bounded.py --settings /root/phoenix-provision/cerberus-observer.json
```

A real native no-change run against the deployed source is recorded separately from the earlier successful replacement. Six installer guard/atomicity tests cover unknown source refusal, root admission, exact matching/no change, old digest, failed sync preserving prior bytes and required-mode atomic placement. Do not treat that no-change admission as a fresh-appliance installation. Preserve a root-private checkpoint, render with protected local bindings, verify its expected digest and native PHP syntax, then atomically replace only the receiver while preserving root ownership/mode. The existing fixed SSH command loads that source on its next normal invocation; no sshd, OPNsense, Monit, API or application restart is necessary. Confirm a later original minute-cycle receipt has the new `observation_limits`, available/fresh matching identity and four core checks, then independently check MON and Phoenix. The source-only install commands below do not themselves constitute an atomic known-source upgrade; retain those preflight and rollback gates when applying them.

For a verified regression, restore only the exact checkpointed `receiver-before.php` with its original root:wheel/0700 and the independently recorded old digest, recheck PHP syntax, and observe the next original scheduled receipt. Do not change configuration, keys, timers or original observation history. The old source has unbounded native commands again; correcting the current implementation is preferable when safe. The native fixtures and failed scratch files are separate from the protected rollback checkpoint.

The current registered cohort is 8/8, all 39 functional checks pass, and 22 source contracts are supervised. Independent MON reports 21 healthy source indicators; the remaining source is the deliberately stopped Range scanner, for which no scan coverage is claimed. Original three integrity findings and the 604800-second observation target remain. This component does not close original historical authorization, sustained capture/security, persistent new-appliance identity/bootstrap, complete upstream/base/MON/current-browser or whole-environment rebuild/restore acceptance.


This recovers the actual installed OPNsense/PHP observation program as a fixed template, a strict local renderer, settings schema, original controller owner units, authorization example and native source/transport evidence. Twelve explicit local bindings replace all site addresses and rule identities. Rendering with the protected original settings reproduced the deployed program byte for byte; no appliance configuration was changed.

[PHP template](daemon-phoenix-observe.php.in) · [Renderer](render.py) · [Local settings schema](settings.example.json) · [Existing key-policy shape](authorized-key.example) · [Original schedule](units/) · [Tests](test_render.py) · [Pins](SOURCE-MANIFEST.json) · [Actual native acceptance](verification.json)

## What the operator gains

The same fixed observer supports Phoenix's Cerberus detail, native Monit and LLDP views, Wake inventory, local Wazuh-source counts, WAN byte counters, provider-tunnel path/location/exit observations and two protected-policy/route checks. The [registered health producer](../host-liveness/README.md) uses only fresh identity and four appliance-core Monit checks from this feed. This source recovery makes that previously implicit receiver dependency inspectable and reconstructable; it does not add a new running service or listener.

| Output | Source and scope | Limitation |
|---|---|---|
| LLDP | Native neighbor/chassis JSON | Missing plugin or failed command stays unavailable; discovery is not routing proof |
| Monit | Native text summary | Appliance core checks and remote subjects are different; this observer never restarts them |
| Wake inventory | Existing OPNsense XML entries | Descriptions/interface/MAC are runtime data; no wake packet or shutdown test |
| Local ingestion | Selected Wazuh agent/collector counters; at most 512 KiB of recent combined syslog classified by program | Does not prove manager decoding or indexed arrival; [delivery verification](../../phoenix-clean-install/providers/delivery/README.md) is separate |
| WAN | Kernel interface byte counters and boot marker | A consumer must calculate rates and handle boot/counter resets; actual exit identities remain local |
| Provider path | Existing gateway states, wg4 flags/handshake, two bounded source-bound echo requests | Gateway delay alone is allowed only with current handshake/link/probe; not a measured bandwidth result |
| Location/exit | Existing fixed local Python helpers | Their protected profile/state and independent exit-check policy remain dependencies |
| Protected paths | Exactly two configured rule UUIDs and seven FIB lookups | Does not evaluate full policy-routing/NAT/existing states or establish an end-to-end client path |

The output intentionally includes sensitive live topology/identities for local administration. Never publish its raw JSON, settings, key material or screenshots without a separate review. The template and dated receipt contain no current site bindings.

## Verified placement, versions and dependencies

Native receiver: `/usr/local/sbin/daemon-phoenix-observe.php`, root 0700, OPNsense 26.7.8_2 / PHP 8.5.12 with SimpleXML. Current controller: Debian 13/Python 3.13; renderer uses Python 3.11+ standard library, with no pip dependency. The observer uses OPNsense's native `/conf/config.xml`, `configctl`, `wg`, `pfctl`, interface/route/sysctl/netstat tools and installed Monit/LLDP commands. Optional Wazuh state inputs and source files must retain their existing privileged access. Missing optional data is not proof of complete coverage.

The fixed external helpers are `/usr/local/libexec/daemon-proton/location_observer.py` and `/usr/local/libexec/daemon-proton-exit-state.py`; see [profile location](../../../automation/proton-location/README.md) and [exit observation](../../../automation/proton-exit-display/README.md). This package does not create a provider profile, change its route, enable a new exit probe, enroll Wazuh or configure Monit/LLDP/firewall policies. Build/accept those independent dependencies first.

Controller [collector source](../../phoenix-clean-install/payload/opt/daemon/phoenix/execution/cerberus_status_monitor.py) is an existing integration. Its protected observer identity and verified host pin are supplied separately. The full collector also reads the infrastructure security source and invokes the existing bandwidth reader; reconstructing just this receiver does not accept that complete chain. The original `phoenix-cerberus-observer.service` and minute timer are included as dependencies. The native timer is monotonic: a blank realtime deadline does not indicate a failed timer.

The current generated-key-path assumption was checked rather than trusted: this installation's matching entry is in `/root/.ssh/authorized_keys`, not `/var/etc/ssh/authorized_keys/root`. Exactly one matching key is source-restricted to one source, with `restrict` and the fixed PHP command. A fresh strict-pinned SSH connection requesting only harmless `/usr/bin/true` returned the forced observer JSON instead; client commands cannot replace the fixed program through that key. No raw key line or key material was collected for publication. Other management identities and authorization remain unchanged.

## Reconstruct the receiver from Git

Run these preparation commands on a trusted administration/controller system from the complete reviewed checkout:

```sh
set -e
python3 -B -m unittest discover -s implementations/monitoring/cerberus-observer -p 'test_*.py'
cd implementations/monitoring/cerberus-observer
umask 077
sudo install -d -m 0700 /root/phoenix-provision
sudo install -m 0600 settings.example.json /root/phoenix-provision/cerberus-observer.json
```

Fill the protected settings locally. The fields bind only canonical unicast IPv4 addresses, two distinct canonical firewall-rule UUIDs and seven distinct route targets. Their order matches the existing source contract. They are site data, not client-selected execution parameters. Unfilled placeholders, unknown fields, shell characters, duplicate targets/UUIDs and wrong counts stop rendering. No password, private key or API token belongs in this settings file.

For comparison against an existing protected copy, without any output file:

```sh
sudo python3 render.py --settings /root/phoenix-provision/cerberus-observer.json --check-against /root/phoenix-provision/installed-observer.php --expected-sha256 "$INDEPENDENTLY_RECORDED_NATIVE_SHA256"
```

Expected: `matches_current:true`, hash equality, no bindings printed and no production write. The installed copy must be root-private and obtained through the established pinned management channel. A previously unknown native source must be reviewed before treating its hash as authority. Source equality validates this receiver, not an unknown rule/route configuration.

For a new, deliberate receiver build:

```sh
sudo python3 render.py --settings /root/phoenix-provision/cerberus-observer.json --output /root/phoenix-provision/daemon-phoenix-observe.php
```

The renderer refuses to overwrite an existing path, rejects symlink/FIFO/public inputs, writes only a new 0600 candidate under a private directory, and prints only aggregate/hash results. It does not connect to Cerberus or install anything. Transfer that candidate through the existing verified management process to a root-private staging directory on the new appliance. Then, on that appliance:

```sh
set -e
/usr/local/bin/php -l /root/phoenix-provision/daemon-phoenix-observe.php
sha256 -q /root/phoenix-provision/daemon-phoenix-observe.php
```

Compare the digest to the locally approved rendered candidate. Before deliberate installation preserve any prior native receiver with root-private ownership/mode and its digest. If the path is absent or its existing source was independently reviewed, the exact placement command is:

```sh
install -o root -g wheel -m 0700 /root/phoenix-provision/daemon-phoenix-observe.php /usr/local/sbin/daemon-phoenix-observe.php
/usr/local/bin/php -l /usr/local/sbin/daemon-phoenix-observe.php
```

Do not overwrite an unknown installed program to make this command succeed. An existing installation needs no deployment merely because its source is now published; the dated acceptance changed none.

### Authorization and controller activation

The [one-line public-key example](authorized-key.example) is a policy shape, not an account-bootstrap command. Supply only the dedicated observer's existing public key, the exact verified controller source and the fixed command. Keep `restrict`; do not give this key an interactive shell, forwarding, arbitrary arguments or a broad source network. Preserve other management keys. Use the new appliance's native persistent SSH/configuration mechanism and verify its effective `AuthorizedKeysFile`; never assume that copying a generated file will survive an update. Complete persistent user/key bootstrap on a new appliance is still an unaccepted prerequisite, not an automated capability claimed here.

The original native acceptance tested the existing persistent key path, actual restrictions and forced behavior, without changing authentication or restarting sshd. No controller private key is copied into this package. Install controller source/dependencies before activating its original owner units. Once its native transport and all existing downstream permissions are accepted:

```sh
sudo systemd-analyze verify /etc/systemd/system/phoenix-cerberus-observer.service /etc/systemd/system/phoenix-cerberus-observer.timer
sudo systemctl daemon-reload
sudo systemctl start phoenix-cerberus-observer.service
systemctl show phoenix-cerberus-observer.service -p Result -p ExecMainStatus
systemctl show phoenix-cerberus-observer.timer -p ActiveState -p SubState -p NextElapseUSecMonotonic
```

On a fresh controller only, deliberately enable the included existing minute timer after the first accepted receipt. Do not install another duplicate timer. On this live installation the original timer was already active/waiting and was left untouched.

## Acceptance, stop conditions and rollback

Read the actual local `cerberus-current.json`: available, matching identity, nonfuture age below 180 seconds and native Monit available; verify the four required core checks through the registered-health result. Check an independent later timer cycle and consumer/UI age rather than inferring success from a running process. Gateway, LLDP, Wazuh, exit state and policy evidence have their own availability/limits; root `available:true` is not a pass for all subcomponents. No application restart, arbitrary scan, wake test or firewall reload is necessary for this source-only acceptance.

Stop for unknown pins/keys/source/bindings, ineffective authorization restrictions, invalid XML/PHP dependencies, stale/malformed native JSON, missing required native core checks or a changed protected management path. The earlier recovered program used fixed command strings and a bounded log tail but had no native command deadline; that historical limitation is superseded by the current bounded helper and native acceptance above. Full PHP/XML/filesystem sandboxing and a complete appliance rebuild are still not claimed. Native output includes runtime identities and must remain in the trusted administration boundary.

There was no production change to roll back in this acceptance. Remove only this owned private candidate if rendering fails; do not delete native state/history, keys or profiles. If an operator later deploys a deliberate replacement, restore only the exact checkpointed receiver with its original root/mode/digest through the existing management path, recheck syntax and wait for the existing minute collector. Preserve concurrent unrelated changes; do not alter SSH/firewall policy to force success. Original observer window, retry histories and integrity findings remain unchanged.

[Dated proof](verification.json): exact rendered/native SHA-256, native syntax, one restricted key, forced harmless-command override and fresh existing scheduled consumer with four core checks. Seventeen local source/binding/filesystem safety tests pass. This closes source recovery and existing transport acceptance only. Fresh OPNsense installation/persistent identity bootstrap, all upstream helper/authority configuration, clean current-browser assembly, full environment restore, original security reviews and unchanged seven-day/final acceptance remain separate unfinished gates.
