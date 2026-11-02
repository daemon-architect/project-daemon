# Functional observation from a clean controller

[Controller build](../../README.md) · [Canonical worker and tests](../../../monitoring/functional-assurance/README.md) · [Recovery feed](../inventory/RESTORE.md)

This provider checks real DNS sets, trusted HTTPS response contracts, six application APIs, ten source-correlated Security Onion deliveries and the configured Wazuh agent/global-index observations. It does not submit a media request, download, import, playback, service restart or remediation. The current complete cohort is 39 checks, including six actual suite web pages and the canonical Plex DNS identity. Dated acceptance below records the original 32-check cohort. A missing host does not discard other observations.

The worker no longer imports the general workflow observer. Its separate transport specifies the existing protected SSH identity, previously verified host pins and exactly three application roles. Ambient SSH configuration, agents, forwarding and unpinned hosts are disabled. Remote code is only the root-owned canonical probe and its enumerated role. Results must match that role's application IDs, current clock and complete authenticated proof; unknown API fields and bodies are discarded.

The existing management key remains an administrative credential on its authorized hosts. This migration constrains the collector's use of that key; it does not turn the key into a server-enforced read-only identity. No key value, SSH authorization or application configuration is changed. Stronger server-enforced role separation is a distinct migration, not an outcome claimed here.

## Inputs, authority and dependencies

| Input | Required state |
|---|---|
| Fresh controller | Accepted Debian 13 / Python 3.13 read-only base; `phoenix-web` group; OpenSSH client and `getent` |
| Worker sources | The three files in [source manifest](SOURCE-PROVENANCE.json); canonical copies under `implementations/monitoring/functional-assurance` |
| Site configuration | [Complete 39-check template](configuration.example.json), with every site address and example DNS name replaced |
| Application transport | [Explicit schema](transport.example.json), root-only key/pin paths, three unique existing media roles and private management addresses |
| Host trust | Existing verified entries for all three peers in the root-owned pin file; no trust-on-first-use or automatic key acceptance |
| Protected SSH identity | Supplied separately, root-only, already authorized on the three media hosts; never copied into Git |
| Local security evidence | Root-owned bounded files at the two fixed receipt paths in the configuration; missing or stale data remains unavailable |
| Trust root | The configured public CA certificate; private issuing/server keys are not inputs |
| Consumers | Stable `/opt/daemon/state/phoenix/functional-health-current.json` link to `/var/lib/phoenix-functional/current.json` |
| Schedule and supervision | Existing three-minute timer and `functional` guardian contract, six-minute expiry |

The service retains its existing root observation role to read root-only local evidence and the already authorized management credential. It has an empty capability set, read-only system/home, hidden unrelated credential/observer paths and only one writable state directory. Native egress is deny-all plus explicit private DNS, HTTPS and application peers. The web process can read the result but cannot read the configuration or key, write the output, change the source or trigger a probe through this provider.

## Fresh installation

From a complete reviewed Git checkout, check canonical equality before copying the kit:

```sh
cd implementations/phoenix-clean-install/providers/functional
python3 -B build_payload.py
python3 -B -m unittest discover -s ../../../monitoring/functional-assurance -p 'test_*.py' -v
python3 -B -m unittest discover -s . -p 'test_*.py' -v
sudo python3 -B install.py --unconfigured
sudo python3 -B verify_installed.py
```

Unconfigured staging provisions no mapping or key, permits no network egress and has no healthy observation clock. Native conditions prevent probes. It preserves the real consumer path and exposes unavailable data to the actual web identity. Existing files, units, consumer links and state are refused; this is not an existing-install overlay.

Prepare the site inputs outside the repository using the published platform/network inventory and certificate names. Replace all `<...>` values and `example.invalid` names. Keep both input JSON files root-owned mode 0600 in a root-owned directory; keep the private SSH identity root-only and the verified host-pin file root-owned and not writable by others. Supply the trust certificate and upstream producers separately. The full template preserves all current check IDs, security sources and three media roles; reducing that scope is a policy change, not an installation shortcut.

Activate only the exact staged provider:

```sh
sudo python3 -B activate.py \
  --configuration /root/protected-provision/functional-configuration.json \
  --transport /root/protected-provision/functional-transport.json \
  --resolver '<PRIVATE_DNS_RESOLVER_IPV4>'
```

Or install directly on a fresh base using the same arguments to `install.py` without `--unconfigured`. Activation validates the explicit source/role/peer configuration and host pins before writing it. A successful process with `state: attention` is not a healthy environment: inspect every failed/unavailable result. On an execution failure, activation restores deny-all staging and the exact original unavailable output, preserving failed inputs in a root-only checkpoint.

## Existing controller migration

Use this route only for the original registered direct-SSH media cohort and reviewed worker/probe/unit/timer sources. The guarded upgrade preserves the existing timer, site configuration, trust certificate, SSH key and pins. It requires the same actual 32-check cohort to pass before switching the consumer link. It briefly holds the existing guardian lock, lets the current collector finish and reloads only its own native policy. It does not restart Phoenix or any application.

```sh
sudo install -d -m 0700 /root/protected-provision
sudo python3 -B prepare_existing_transport.py \
  --identity-file '<EXISTING_ROOT_ONLY_MANAGEMENT_KEY_PATH>' \
  --known-hosts-file '<EXISTING_VERIFIED_PIN_FILE_PATH>' \
  --resolver '<PRIVATE_DNS_RESOLVER_IPV4>' \
  --output /root/protected-provision/functional-candidate.json
sha256sum /usr/local/sbin/daemon-functional-assurance \
  /usr/local/lib/daemon/functional_probe.py \
  /etc/systemd/system/daemon-functional-assurance.service \
  /etc/systemd/system/daemon-functional-assurance.timer
```

Put those four reviewed **source** hashes in [the baseline template](upgrade-baseline.example.json), in the matching worker/probe/unit/timer fields, and save it outside Git. Confirm no concurrent source change or unexpected existing functional state before proceeding:

```sh
sudo python3 -B upgrade_existing.py \
  --baseline /root/protected-provision/functional-source-baseline.json \
  --transport-candidate /root/protected-provision/functional-candidate.json
```

The root-only checkpoint retains old source/unit/consumer data. Source drift stops writes or rollback rather than overwriting another administrator's files. A failed native probe cannot become a fresh passing result. The old general observer and its configuration remain intact for their own existing jobs; the functional service cannot load them after cutover.

## Acceptance and routine operation

After a later natural three-minute cycle and guardian refresh, run:

```sh
sudo python3 -B verify_live.py --not-before '<ACTUAL_CUTOVER_EPOCH_SECONDS>'
systemctl show daemon-functional-assurance.service --property=Result,ExecMainStatus
systemctl list-timers --all daemon-functional-assurance.timer
```

The verifier does not refresh a collector. It requires exact installed sources, current native ownership/policy, the exact complete cohort derived from the site configuration, a later observation, web credential denial and the independent guardian. Verify `/api/v1/functional-health` and actual Phoenix Operate desktop/mobile details separately. Test restoration, source-to-index delivery, application state and full reconstruction within their own stated scopes; do not infer them from a running process.

The worker reports application versions and narrowly selected readiness fields, never credentials, raw catalogues, media titles or queue entries. Security Onion requires matching source markers and complete recent queries. A 120-second indexing grace remains pending. Wazuh global index activity is not independent per-agent delivery proof. Resolver tests originate on CTRL; they do not prove another client's path or playback performance.

## Failure and rollback

Stop on changed source/key/pin ownership, host-key failure, changed cohort, wrong trust root, unexpected result fields, stale timestamps, a missing future timer deadline or an incomplete guardian result. Do not replace a pin or add an ambient key fallback to make a failed probe pass.

For an existing-install rollback, let the current service finish, stop only its timer, verify the installed three-source/unit hashes and restore the matching root-only checkpoint's worker, probe, unit and original consumer file with its exact owner/mode. Remove only this upgrade's exact new transport module/policy/configuration after checking their expected hashes. Preserve failed derived state inside the checkpoint. Reload systemd, restore the unchanged enabled timer and verify an actual new observation through the old path. Do not copy a historical observation and assign it a new time. Never remove or rotate the existing management key, change application state, accept integrity baselines or alter an unrelated collector.

Fresh-candidate rollback disables only this provider's timer, waits for its current service, verifies all owned source/unit/link paths and retains the failure receipt before removing the owned candidate through its independent cleanup lifecycle. It is not permission to delete production state.

## Dated acceptance

[Corrected exact-Git lifecycle](verification-clean-20261101.json) passed 88 native checks, all 103 application and three functional source hashes, actual configured activation, real reboot, natural configured postboot writes, six workspaces plus Networks, and graceful owned guest/seed removal. Configured probes used generated candidate-only keys and unreachable fixture peers; every failure remained visible. Base/unconfigured and post-activation checks are explicitly dated as different phases.

[Production acceptance](verification-deployed-20261101.json) passed the unchanged 32-check cohort under the explicit pinned transport, native sandbox/peer policy, a later natural cycle, root/web-group 0640 output, web credential denial, the independent guardian and actual desktop/mobile evidence. A non-peer was reachable before and after but refused inside the native policy; no SSH authentication was attempted in that negative control. [Reviewed live images](SCREENSHOTS.md).

The first unconfigured build did not exercise a configured write. Later live verification caught the old 0644 writer mode; it was corrected and protected by a real-write regression. [Configured isolated verification](verify_configured_isolated.py) now exercises real activation and generated output before/after boot and refuses a NIC or non-read-only deployment. Forty-two focused tests, canonical equality and both repository documentation checks pass. No application/API restart, new key/authorization or native cadence change was needed.

Fresh authenticated upstream activation, full operational-provider authority, whole-environment rebuilding and sustained unattended operation are still separate acceptance work. These component results do not establish a complete environment rebuild or clear security findings.

## Restoring the first transport checkpoint

The online controller checkpoint completed before the writer-mode correction. Its five-copy retention and native completion are verified; exact archive source bytes and a new full restore were not tested. If restoring that first revision, deploy the reviewed corrected source through [the narrow roll-forward command](upgrade_writer_mode.py), then wait for the next native cycle and run `verify_live.py`:

```sh
sudo python3 -B upgrade_writer_mode.py
sudo python3 -B verify_live.py --not-before '<ACTUAL_ROLL_FORWARD_EPOCH_SECONDS>'
```

The command accepts only the known first worker digest or an already-current source, touches only its source and generated file mode, and preserves timestamps, keys, configuration and application state. Unknown source stops the change. This avoids treating an earlier VM checkpoint as containing later source changes.

For an independent online checkpoint, use a unique native oneshot and `systemd-run --no-block` with the existing reviewed `vzdump` snapshot/zstd/five-copy/64 MiB/s policy. Observe the native unit until `Result=success`, `ExecMainStatus=0`, `SubState=exited` and `MainPID=0`; then inspect the actual newest archive/retention metadata before stopping only that finished oneshot. A waiting CLI timeout is not proof of job failure; inspect before any retry.

## Six suite web pages added after original acceptance

The canonical worker now supports bounded `max_body_bytes`, required `body_contains` markers and forbidden `body_excludes` markers. The current template includes six trusted HTTP-200 documents; it does not accept a redirect or offline page as the expected application. `policy.py` validates the same optional fields and retains the existing private-peer derivation. `verify_live.py` requires the exact configured ID set and matching count instead of a fixed historical 32. Historical source hashes and dated acceptance files above remain unchanged.

For the existing configured controller, use the [narrow web-contract update and rollback](../../../media-navigation-recovery/README.md#controller-web-checks). The original `upgrade_existing.py` remains a migration from the original 32-check commissioning state, and must not be rerun against a later controller. A complete new isolated lifecycle for this later web-contract revision is not claimed.

Plex has an existing host DNS name and a distinct certificate identity. The template and narrow config helper now retain both DNS-monitor identities on the same configured address. This adds one DNS check without editing a resolver, certificate, network or peer policy. The intermediate 38-check observation is dated evidence before that dependency reconciliation.

## Canonical delivery input

The functional monitor now reads `/var/lib/phoenix-delivery/current.json` as a regular root-owned file. Its policy and complete template use that path. The API retains a separate stable state link; the functional reader still refuses symbolic links. Existing migration uses the [narrow input reconciler](../delivery/switch_functional_input.py), preserving other settings and a protected checkpoint. Configure the [delivery provider](../delivery/README.md) before functional activation. Infrastructure-security input provisioning remains a separate prerequisite.

The configured isolated verifier derives its negative-check count from the current DNS, HTTPS and media-role configuration. It no longer assumes the commissioning template’s fixed 19 checks; the current expanded template has 26 negative checks. Dated commissioning receipts remain historical.
