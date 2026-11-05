# MON consumer configuration and protected service identity

This package reconstructs the current Prometheus consumer configuration and alert logic, supplies guarded ownership protection and captures the loopback alert adapter as a fully redacted source template with a required local literal profile. It preserves the controller's independent fifteen-second scrape and existing notification pipeline.

[Consumer bundle](BUNDLE.json) · [Local bindings](bindings.example.json) · [Renderer](render.py) · [Ownership guard](protect_config.py) · [Identity policy](identity_policy.py) · [Existing-install identity upgrade](install_identity.py) · [Adapter templates](adapter-bundle/BUNDLE.json) · [Exact adapter renderer](adapter-bundle/render_adapter.py) · [Protected-profile schema](adapter-bundle/profile.example.json) · [Verification](verification.json) · [Source hashes](SOURCE-MANIFEST.json)

## What was recovered and verified

Observed MON: Debian GNU/Linux 13 (trixie), kernel `6.12.115+deb13.1-amd64`, two logical CPUs and Python 3.13.5. Prometheus and promtool report 3.15.0. The original native consumer has thirteen scrape jobs and seven groups containing twenty-three alert rules. The controller target is up and scraped every fifteen seconds; all twenty-three loaded rules report healthy at the dated check.

The ten consumer templates preserve actual job structure, intervals, paths, relabel logic, alert expressions, windows and severity. Targets, site labels and expression string values require the 112 explicit local bindings. Annotation text and unit descriptions are deliberately generic; this is a sanitized reconstruction, not an export of raw configuration. Ten local semantic comparisons matched the native configuration/wiring and alert logic after ignoring the generalized annotations/descriptions. MON's own promtool and systemd verifier accepted the rendered private prefix with existing prerequisites. Every owned prefix was removed; no Prometheus reload/restart or production placement was submitted by the renderer.

The previous configuration directories were service-owned, so the Prometheus account could rewrite even root-owned rule files. The guarded metadata-only change made two directories and three files root-owned/non-writable by the service. All ten file contents stayed identical, the Prometheus PID/start identity stayed unchanged and promtool still validated as the service account. Data under `/var/lib/prometheus` remains service-owned; configuration under `/etc/prometheus` must remain root-owned. No listener, firewall, VPN or credential changed.

The alert adapter previously used shared `nobody`/`nogroup`. An identity-only base-unit patch now selects `DynamicUser=yes` and dedicated `daemon-alert-syslog` user/group. The existing sandbox, executable, loopback port, `/alerts` route and local journal tag remain. Only that adapter was restarted. A resolved informational request returned HTTP 202 and its marker appeared in the local journal. This proves local forwarding, not downstream indexed arrival or external email delivery. Earlier override/incorrect-route attempts rolled back; their private receipts were retained. Final actual unit validation is warning-free. The worker bytes never changed.

## Build inputs and order

1. Provision the observed Debian base and accepted Python/systemd. Establish the protected management path, storage and time prerequisites first.
2. Supply Prometheus/promtool 3.15.0 from the accepted artifact cache. These binary payloads and an authenticated upstream-fetch installer are **MISSING from this component**. The dated native hashes are below; do not claim a complete fresh MON build from a version string.
3. Restore the dedicated `prometheus` service account/group, `/var/lib/prometheus` data ownership, accepted access-policy service and remaining exporter/Alertmanager/rsyslog prerequisites. Their full bootstrap and independent notification credentials/delivery remain separate. Stop before opening a listener if its firewall/access-policy source or allowed consumers are unverified.
4. Fill the explicit local binding profile from the protected site inventory. Keep it root-readable and out of Git. Restore the adapter's separate protected literal profile from the private backup/rebuild-input store.
5. Render and validate into a new private prefix. Inspect the declared units and prerequisites. Only then place selected files with root ownership and activate the accepted services.
6. Confirm exact runtime source, actual scrapes/rule evaluation, adapter HTTP/journal delivery, current Phoenix evidence and later ordinary schedule receipts. Isolated whole-OS/complete-MON/whole-environment restore acceptance is still **MISSING**.

| Native binary | SHA-256 |
|---|---|
| `/opt/prometheus` | `dac83d1d1007961de3b9ba624942c9af0c192ee3df262ac47ef390bcade71c65` |
| `/opt/promtool` | `c736d55d3ccd959fe48329965fb5cb671d45585a9483954766448035100ff75c` |

## Render and validate the consumer

```sh
python3 -B -m unittest discover -s implementations/monitoring/mon-consumer -p 'test_*.py'
umask 077
sudo install -d -m 0700 /root/daemon-mon-build
sudo cp implementations/monitoring/mon-consumer/bindings.example.json /root/daemon-mon-build/bindings.json
sudo chmod 0600 /root/daemon-mon-build/bindings.json
```

The current 112-entry consumer binding profile is saved root:root 0600 at `/var/lib/daemon/rebuild-inputs/prometheus-bindings.json` on MON. Restore it separately through the protected backup path; it is never a Git artifact. The example contains placeholders. Fill every placeholder locally. Endpoint values are host/address with optional port; labels and expression strings have separate constrained types. Unknown/missing values, newline/quote injection, digest differences, symlinked source and existing output are refused. The supplied profile is never printed.

```sh
sudo python3 implementations/monitoring/mon-consumer/render.py --bindings /root/daemon-mon-build/bindings.json --output /root/daemon-mon-build/new
```

Expected: ten files under the new prefix and zero service actions. For syntax checking, change **only the private staged configuration's** `rule_files` location from `/etc/prometheus/rules/*.yml` to `/root/daemon-mon-build/new/etc/prometheus/rules/*.yml`; never edit the live file for this check.

```sh
sudo /opt/promtool check config /root/daemon-mon-build/new/etc/prometheus/prometheus.yml
sudo env SYSTEMD_UNIT_PATH=/root/daemon-mon-build/new/etc/systemd/system:/etc/systemd/system:/run/systemd/system:/usr/lib/systemd/system systemd-analyze verify --man=no /root/daemon-mon-build/new/etc/systemd/system/prometheus.service
```

The native proof executed this relocation and both validators against its owned prefix. Existing native dependencies were used; it was not an empty host. On an accepted fresh target, copy the selected configurations/rules as root:root 0644 and directories as root:root 0755; keep Prometheus data service-owned. Validate as the `prometheus` account before the separately authorized reload/start. This package does not blindly merge/overwrite a live configuration or enable missing access-policy components.

## Exact alert-adapter reconstruction

All original literal values, numbers, f-string text and comments were removed from the public templates. The source structure remains; eighty local literal entries restore the exact unit and worker bytes. The real profile is stored root:root 0600 at `/var/lib/daemon/rebuild-inputs/alert-adapter-literals.json` on MON, within a 0700 directory. Include this required input in the protected VM/configuration backup; it is never a Git artifact. Losing that profile leaves this reconstruction incomplete. The example deliberately contains placeholders, not deployable secrets or guessed program text.

```sh
sudo python3 implementations/monitoring/mon-consumer/adapter-bundle/render_adapter.py --profile /var/lib/daemon/rebuild-inputs/alert-adapter-literals.json --output /root/daemon-mon-build/adapter
```

Expected: two exact native hashes, no service action and no literal values printed. Missing/extra literals, source tampering, non-regular templates, changed output hashes and existing outputs stop reconstruction. The actual native proof matched both deployed files byte for byte and removed the owned prefix. Supply that private profile separately on a new MON; Git alone does not provide it.

After all fresh-target prerequisites are accepted, the explicit placements are:

```sh
sudo install -o root -g root -m 0755 /root/daemon-mon-build/adapter/usr/local/sbin/daemon-alertmanager-syslog /usr/local/sbin/daemon-alertmanager-syslog
sudo install -o root -g root -m 0644 /root/daemon-mon-build/adapter/etc/systemd/system/daemon-alertmanager-syslog.service /etc/systemd/system/daemon-alertmanager-syslog.service
sudo systemd-analyze verify --man=no daemon-alertmanager-syslog.service
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-alertmanager-syslog.service
```

These activation commands are for an accepted fresh target; this pass accepted existing-MON prefix reconstruction and the separately guarded existing-adapter upgrade. Do not apply a legacy shared-account unit without its identity correction. The existing worker binds only loopback and forwards to the local syslog/journal pipeline; do not expose the webhook to untrusted clients.

## Guarded existing-host upgrades and rollback

`protect_config.py` defaults to a read-only check. Its profile is an exact ten-path SHA-256 map, generated locally from the reviewed native source. Real site configuration and its profile remain protected. It refuses unknown files, ACLs, unsafe parents, changing source/inodes and unreadable/invalid configuration. `--apply` changes ownership/modes only after preserving original metadata in a new private checkpoint, and checks the same Prometheus process and service-account readability afterward. Automatic failure rollback restores original metadata; it never changes configuration bytes.

```sh
sudo python3 implementations/monitoring/mon-consumer/protect_config.py --profile /root/daemon-mon-build/ownership-profile.json
sudo python3 implementations/monitoring/mon-consumer/protect_config.py --profile /root/daemon-mon-build/ownership-profile.json --apply --checkpoint /var/backups/daemon/mon-ownership-accepted
```

The profile shape is `{"sha256":{"/absolute/allowed/path":"<REVIEWED_SHA256>"}}`; the exact allowlist is in `FILES`. Do not replace the profile with a freshly generated map merely to accept an unexplained configuration change. The check is an acceptance tool, not a new continuously running owner or an automatic rewrite of unknown configuration.

The one-time legacy adapter upgrade consumes `{"expected":{"/etc/systemd/system/daemon-alertmanager-syslog.service":"<REVIEWED_LEGACY_SHA256>","/usr/local/sbin/daemon-alertmanager-syslog":"<REVIEWED_WORKER_SHA256>"}}` on standard input:

```sh
sudo python3 implementations/monitoring/mon-consumer/install_identity.py < /root/daemon-mon-build/legacy-identity-profile.json
```

It requires the exact active old shared identity, no unexpected drop-ins, pinned source and no unrelated pending manager reload. It validates the candidate before atomic placement, checkpoints the original unit, restarts only the fixed adapter, waits for readiness and validates dedicated UID plus the correct HTTP/journal contract. It is an existing-install transformation, not a fresh worker installer. On the already upgraded host, leave the accepted unit unchanged.

For an identity rollback after a genuine regression, stop only the adapter and restore the selected `before.service` from the returned private checkpoint, verify it, reload the manager and restart only the adapter. This deliberately reintroduces the older shared-account configuration and is a recovery path, not the preferred security state. For metadata rollback, use only the checkpoint's exact paths, source hashes/inodes and prior uid/gid/modes, retaining root control of configuration. Do not remove Prometheus data, reset observations or change networking. The initial real failed adapter attempt exercised source rollback; accepted later proof retains the corrected webhook path and warning-free validation.
