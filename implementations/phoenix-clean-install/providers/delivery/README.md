# Enterprise delivery verification

[Phoenix build](../../README.md) · [Functional provider](../functional/README.md) · [Native coverage guard](../../../enterprise-delivery-proof/README.md) · [Freshness supervisor](../../../phoenix-coverage-freshness/README.md)

## Purpose and implementation

Ten existing Enterprise sources write native coverage-guard receipts. The controller collects them and searches Security Onion for their existing unpredictable markers, matching source identity and query completeness. Collection submits no log marker, restarts no agent/application and changes no credential, network or integrity baseline.

The old classifier could verify an incompletely described or threshold-counted query. Its cache trusted a verified label without requiring matching identity and explicit completeness; a malformed probe could also break the whole collection phase. The replacement requires successful complete shard metadata, a non-timeout result, an exact total at most 100, all returned hits and matching source identity. Cache reuse checks the same marker and valid evidence timestamps. A bad source remains independent. Tests reproduce those failure classes; they do not establish exploitation.

[Production evidence](verification-deployed.json) records ten real verified sources, a later natural cycle, all 39 functional checks and a healthy independent guardian. The native peer policy permits its registered query peer and blocks an otherwise reachable unregistered peer. [Isolated exact-Git acceptance](verification-isolated.json) separately passed a fresh Debian installation, 111 installed-source hashes, native provider/permission checks, actual reboot, natural postboot attempts, six browser workspaces and the configured Atlas drawer. The owned NIC-free guest and temporary seed were removed. This does not establish fresh authenticated upstream delivery or whole-environment rebuilding.

| Input | What it provides |
| --- | --- |
| [delivery_assurance.py](delivery_assurance.py) | Configuration, pinned transport, bounded collection, cache/query validation and atomic output |
| [delivery_query.py](delivery_query.py) | Bounded read-only Security Onion query and source correlation |
| [site.example.json](site.example.json) | Complete target/query/key/pin schema with explicit local placeholders |
| [service](daemon-coverage-receipts.service), [timer](daemon-coverage-receipts.timer) | Native role, filesystem protection, empty capabilities and private-peer boundary |
| [install.py](install.py), [activate.py](activate.py) | Fresh unconfigured installation and guarded configuration activation |
| [upgrade_existing.py](upgrade_existing.py) | Checkpointed, digest-guarded existing-controller migration |
| [switch_functional_input.py](switch_functional_input.py) | Change only the functional monitor’s known delivery pointer |
| [verify_installed.py](verify_installed.py), [verify_live.py](verify_live.py) | Actual native fresh and production acceptance |
| [First-deployed helper](history/upgrade-first-deployed.py) | Historical source for the first cutover and its separately corrected consumer dependency; use the current helper |

The worker is `/usr/local/sbin/daemon-coverage-receipts`; its library and query are `/usr/local/lib/daemon/delivery_assurance.py` and `/usr/local/libexec/daemon-delivery-query.py`. Root-only site config is `/etc/daemon/delivery-provider/site.json`. Root:web 0640 output is `/var/lib/phoenix-delivery/current.json`. The API retains the root-owned link `/opt/daemon/state/phoenix/coverage-remediation-current.json`.

The functional monitor reads the canonical **regular file** directly, preserving its strict input check. Other API consumers keep the stable path. The collector’s exact original timer remains five minutes after activation, two minutes after boot and 30 seconds of jitter. Source guard checks and its 15-minute marker cadence are separate. Source receipts expire after 20 minutes; delivery evidence after 30 minutes. Complete zero-hit results inside the first 120 seconds remain pending. Missing markers never authorize a source restart.

## Prerequisites and authority

Tested platforms: controller Debian 13 with Python 3.13.5; query host Oracle Linux 9.8 with Python 3.9.25, both x86-64. [Observed versions](platforms.json). Install the Phoenix base/web group first. The controller requires Python, OpenSSH client/key tools and systemd address filtering. Sources require the existing native guard and `/var/lib/daemon/coverage-guard/current.json`; two sources use their existing Forge guest-agent path. Argus requires its authorized `so-elasticsearch-query` and actual syslog/host-log streams. [Source-side implementation](../../../enterprise-delivery-proof/README.md) is an upstream prerequisite, not proof that an empty host is already configured.

Supply the existing management identity and independently verified host pins through the protected recovery process outside Git. This component generates, copies, rotates and authorizes no key. Every peer is an explicit private address; SSH uses one configured identity/pin file, strict checking and no ambient configuration or agent fallback. **The existing server-side key authority remains administrative.** Fixed client commands and native egress limits do not make that authority read-only. Source guard, guest-agent and query privileges remain real external dependencies.

## Ordered fresh deployment

From this directory on the new configured Phoenix base:

```sh
sudo python3 -B install.py
sudo python3 -B verify_installed.py --exercise
```

The installer refuses an existing provider namespace. Unconfigured attempts have `available=false`, `observed_at=null`, a distinct attempt timestamp and no host results. They contact no peer. The native attempt completes so the monotonic timer retains a future deadline; no skipped condition strands it. No key or synthetic healthy data is installed.

Fill every placeholder in a root-only local copy of `site.example.json`: exact source names, private addresses, guest references, query address, existing identity and verified pins. Restore protected key material separately; never put it in shell arguments or reports. Then:

```sh
sudo install -o root -g root -m 0600 /root/protected-provision/delivery-site.json /root/delivery-site.json
sudo python3 -B activate.py --site /root/delivery-site.json
systemctl show daemon-coverage-receipts.service -p Result -p ExecMainStatus
systemctl list-timers --all daemon-coverage-receipts.timer
```

Activation requires exact installed source, untouched deny-all state and valid protected inputs. It derives the site’s private-peer policy and attempts real collection. Configuration success does not establish source health. Configure the functional provider only when both its delivery and infrastructure-security inputs are genuinely available. A fresh isolated test must use generated candidate-only identities and no production network; it cannot establish authenticated production delivery.

## Existing-controller deployment

Create a root-only baseline JSON object mapping these four absolute paths to independently reviewed current SHA-256 values: `/usr/local/sbin/daemon-coverage-receipts`, `/usr/local/libexec/daemon-delivery-query.py`, `/etc/systemd/system/daemon-coverage-receipts.service` and its `.timer`. Stage the filled site config using the **same** cohort, query destination, identity and pins. Review current native source/functional health first.

```sh
sudo python3 -B upgrade_existing.py --baseline /root/protected-provision/delivery-baseline.json --site /root/protected-provision/delivery-site.json
```

The helper checks drift, source cohort, timer bytes and new namespace, holds the existing guardian lock and stops only collector timers. Active collectors must finish naturally. It checkpoints source/config/consumer metadata, creates the explicit provider, updates the functional pointer before replacing the API link and requires actual native collection. Timer bytes, source agents and key authority are retained. The combined functional transition is a refinement after the first deployment: its plan/guards are tested, while the production consumer correction was executed separately.

The first cutover produced valid delivery data but exposed the functional reader’s refusal of the new stable link. A one-field correction made it read the regular canonical file. This initial incompatibility is retained in the receipt; the current schema/template/migration order reflect it. For that specific intermediate installation, verify the configuration digest and use:

```sh
sudo sha256sum /etc/daemon/functional-assurance.json
sudo python3 -B switch_functional_input.py --expected-current-sha256 '<REVIEWED_CURRENT_CONFIG_SHA256>'
```

Do not rerun the fresh installer or first-deployed historical helper over a configured provider.

## Acceptance and operation

After a later natural collector cycle and functional/guardian refresh:

```sh
sudo python3 -B verify_live.py --not-before '<ACTUAL_FINAL_CUTOVER_EPOCH_SECONDS>'
systemctl list-timers --all daemon-coverage-receipts.timer
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

Require exact installed sources, current real markers for the complete intended cohort, matching identities, complete query/cache evidence, correct canonical input, protected output/key permissions, native sandbox/policy, future timer deadline and later healthy functional/guardian data. Check actual Phoenix Security coverage/Operate details and Records/Git. Unit success alone does not verify delivery. Never replace an old observation’s timestamp to make it current.

Tests cover incomplete query metadata, thresholds/truncation, identity mismatch, cache poisoning, clocks/nonfinite JSON, malformed-source isolation, guest response completeness, input preservation, source guards, transport restrictions and real writer permissions. The production negative control used TCP handshakes only, without authentication. These checks do not prove endpoint integrity, every event type, malware absence or full autonomy.

## Failure and rollback

Stop on unknown source/ownership drift, missing pins/key, changed cohort/timer, an active/concurrent writer, failed native collection, unexpected policy, stale evidence or mismatched consumers. Missing delivery evidence is not permission to change a source, firewall, credential or integrity baseline.

Root-only originals live under `/var/backups/daemon/delivery-provider-*`. Automatic rollback requires an inactive collector, exact owned new hashes and unchanged unmodified files. It restores matching source/unit/config metadata and the functional pointer with the old regular output, removes only matching new files and restores collector timers. Concurrent changes stop rollback with the checkpoint retained. This failure rollback branch has not been exercised live.

For manual rollback: stop only collector timers, let both collectors finish, verify current hashes, restore matching checkpoint source/unit/config/consumer with original owner/mode/ACL, and restore the functional input coherently with the old output. Reload systemd, restore previously enabled timers and verify a genuinely new observation through the old path. Preserve failed derived state and dated receipts. Do not remove credentials, restart source applications or accept integrity baselines.

VM backups preserve configured controller inputs and identities; Git preserves code/templates. An older controller restore needs matching producer and functional-input revisions before acceptance. Real delivery, isolated fresh installation, authenticated upstream rebuilding, the remaining infrastructure-security producer, operational authority and whole-environment recovery are separate acceptance claims.

## Rebuild manifest gate

The first exact-Git candidate stopped before functional installation: the prior web-check source changed while its installer manifest still held the old digest. The guard correctly refused the source; production was unaffected. The current functional manifest now pins the reviewed worker. [Offline consistency check](../../../../tests/verify_rebuild_manifests.py), [negative tests](../../../../tests/test_rebuild_manifests.py) and [read-only hosted CI](../../../../.github/workflows/rebuild-contracts.yml) check source hashes and canonical copies on pushes. CI uses no lab credentials, reaches no lab system, installs no dependencies and does not establish branch-protection enforcement. The official checkout action is pinned to an immutable reviewed release commit.

## Repeating the isolated acceptance

Use an owned disposable Debian 13 VM with no NIC, onboot disabled, bounded resources and an independent cleanup deadline. The accepted build used two vCPUs, 3 GiB RAM, a 16 GiB disk, already cached/pinned packages and console assets, and a generated candidate-only password/test certificate. Restore no production identity or database. Install the base and empty-map brokers using the parent runbook, then run these from the corresponding directories in dependency order:

```sh
python3 -B providers/model/install.py
python3 -B providers/inventory/install.py --unconfigured
python3 -B providers/service-directory/install.py --unconfigured
python3 -B providers/functional/install.py --unconfigured
python3 -B providers/delivery/install.py
python3 -B providers/network-definitions/install_site.py --source providers/network-definitions/site.example.json
python3 -B providers/inventory/verify_installed.py
python3 -B providers/service-directory/verify_installed.py
python3 -B providers/functional/verify_installed.py
python3 -B providers/delivery/verify_installed.py --exercise
python3 -B providers/functional/verify_configured_isolated.py --activate
```

Run these commands only in that NIC-free read-only candidate. The functional acceptance helper generates its own isolated key and deliberately unreachable peers. Its 26 real observations must report failure/unavailability. It does not produce positive health fixtures. The delivery provider remains unconfigured and deny-all.

Record the request time and boot identity, gracefully reboot the candidate, and wait for guest-agent readiness and a new boot before running acceptance. Do not start collectors manually after boot. Require a new natural delivery attempt after the reboot request, a current configured-functional observation, enabled timers, unchanged installed hashes/permissions and actual protected browser views:

```sh
python3 -B providers/delivery/verify_installed.py --not-before '<REBOOT_REQUEST_EPOCH_SECONDS>'
python3 -B providers/functional/verify_configured_isolated.py --after-boot
python3 -B providers/network-definitions/install_site.py --source providers/network-definitions/site.example.json --check
```

The accepted receipt names the precise Git commit, platform versions, counts and failure corrections. The base authentication/read-only and unconfigured provider checks were run before activation; broker boundaries, model, directory/inventory, Atlas metadata, delivery attempts and browser authentication/views were checked again after reboot. The loopback-only browser relay returned actual guest HTTPS responses over QEMU guest-agent stdin and submitted only login POSTs. Native trusted TLS was checked separately. Inspect the six workspaces and Networks drawer; all must retain their read-only notice, missing evidence must remain unavailable, and labels must fit without overflow. Remove only the owned guest and its candidate seed after acceptance. Stop on drift, false health, an absent future timer deadline, failure to reboot or cleanup failure.
