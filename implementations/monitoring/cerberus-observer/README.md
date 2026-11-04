# Cerberus restricted observation receiver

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

Stop for unknown pins/keys/source/bindings, ineffective authorization restrictions, invalid XML/PHP dependencies, stale/malformed native JSON, missing required native core checks or a changed protected management path. The recovered program uses fixed command strings and bounded log-tail reads, but does not impose a global execution deadline on every native command; the existing collector's 20-second SSH deadline cannot prove a stuck remote child was killed. Full per-command sandbox/deadline hardening is not claimed by publishing this exact historical runtime. Native output includes runtime identities and must remain in the trusted administration boundary.

There was no production change to roll back in this acceptance. Remove only this owned private candidate if rendering fails; do not delete native state/history, keys or profiles. If an operator later deploys a deliberate replacement, restore only the exact checkpointed receiver with its original root/mode/digest through the existing management path, recheck syntax and wait for the existing minute collector. Preserve concurrent unrelated changes; do not alter SSH/firewall policy to force success. Original observer window, retry histories and integrity findings remain unchanged.

[Dated proof](verification.json): exact rendered/native SHA-256, native syntax, one restricted key, forced harmless-command override and fresh existing scheduled consumer with four core checks. Seventeen local source/binding/filesystem safety tests pass. This closes source recovery and existing transport acceptance only. Fresh OPNsense installation/persistent identity bootstrap, all upstream helper/authority configuration, clean current-browser assembly, full environment restore, original security reviews and unchanged seven-day/final acceptance remain separate unfinished gates.
