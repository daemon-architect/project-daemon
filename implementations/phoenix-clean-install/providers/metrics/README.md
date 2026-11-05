# Controller metrics and independent MON checks

The controller exports health, recent-history counts and guardian outcomes through the existing port 9124 endpoint. MON independently scrapes it every 15 seconds and evaluates endpoint, stale-supervisor, bounded-recovery and security-finding alerts. This directory supplies the actual worker, bounded history helper, strict metrics adapter, protected local settings, shared source pins, existing units/access contract, fresh/existing installers, native CLI, tests and consumer inputs.

[Worker](control_exporter.py) · [Profile schema](exporter_config.py) · [Monitoring adapter](monitoring_metrics.py) · [History reader](daemon_bounded_state.py) · [Fresh placement](install.py) · [Known-source migration](upgrade_existing.py) · [Native proof](accept_native.py) · [Tests](test_metrics.py) · [Pins](SOURCE-MANIFEST.json) · [Dated receipt](verification.json)

## Data and failure semantics

The existing worker reads fixed local health, event, decision, authorization, action and guarded-action files. It retains a bounded recent window: at most 16 MiB and 2,000 records per history, with 1 MiB oversize-line omission. Original history is never trimmed by this exporter. These are window gauges, including legacy names ending in `_total`; they are not lifetime counters. The shared reader bytes remain unchanged for its other consumers.

Summary JSON now has a protected configurable byte bound (default 1 MiB), regular-file/no-symlink/nonblocking reads, object/schema checks and explicit input-availability gauges. FIFO, malformed/oversize JSON, invalid host/counter shapes and missing data do not turn into a healthy summary or crash the endpoint. Type/status/action labels are length/control-character bounded. Unexpected generation failure returns 503, which MON treats as scrape failure. `/metrics` is the only supported route; connections have a five-second socket timeout.

Guardian metrics share the exact current 22-contract registry. Future/nonfinite/non-numeric timestamps cannot pass validation. A stale snapshot cannot keep per-source healthy indicators green. Valid finding counts remain exposed when another row is malformed, duplicated or stale; this retains security attention without falsely declaring the workflow current. Duplicate findings are not added twice. The preexisting MON rule already checked future clocks independently; the adapter now validates them too. This is additional validation, not a claim that the previous rule ignored future dates.

The existing `daemon_control_execution_enabled=0` gauge describes only the legacy unguarded execution path. Guarded brokers have their own authority and receipts; this metric does not claim those brokers are disabled. The [registered reachability repair](../../../monitoring/host-liveness/README.md) now supplies actual 8/8 strict/native/local health, and independent MON sees health/source 1 and hosts 8/0. Earlier aggregate Cerberus-authentication failures are historical evidence, not current router outage or authority to broaden login. Application/security acceptance remains separate.

## Placement, dependencies and trust

| Item | Current placement/boundary |
|---|---|
| Runtime | `/opt/daemon/scripts/daemon-control-exporter.py`, `exporter_config.py`, `monitoring_metrics.py`, `daemon_bounded_state.py` |
| Shared registry | [Current source](../freshness/monitoring_contracts.py), installed at `/usr/local/lib/daemon/monitoring_contracts.py` |
| Installer write helper | [Pinned shared helper](../freshness/freshness_policy.py), exact protected bytes; not a scrape dependency |
| Profile | `/etc/daemon/control-metrics.json`, root 0600; [template](settings.example.json) |
| State | Explicit local state directory; fixed relative paths, no HTTP-selected file path and no production data shipped in Git |
| Service | [Existing unit/drop-ins](units/), root with no-new-privileges/private devices/temp, hidden homes and read-only system filesystem; IPv4/local sockets only |
| Resources | Existing 192 MiB high/256 MiB maximum, no swap, 50% CPU and 15-second stop bound; unchanged |
| Access | [Generic nft template](access.nft.example), loopback plus one private MON source for existing ports 9124–9130, others dropped |
| Consumer | [Fixed scrape-job input](mon/scrape.example.yml), [actual four alert rules](mon/daemon-monitoring-supervision.yml) |

Observed controller and MON platform: Debian 13 amd64, controller Python 3.13 standard library, MON Prometheus 3.15.0 at `/opt/prometheus` with `/opt/promtool`. This package does not install/rebuild all of MON, its upstream binary, Alertmanager delivery or the other six exporters. Those are separate reconstruction dependencies. Existing MON configuration/rules passed its installed validator; no new YAML parser/package was installed.

Fresh settings bind only loopback. The port is fixed at 9124 so a profile cannot escape the access-policy port contract. The live known-source upgrade preserves its explicit existing wildcard IPv4 bind behind the existing restrictive nft table. IPv6/public/multicast binding is refused. Raw metrics are plaintext on this existing restricted management path; this package does not claim end-to-end TLS. Root remains the reader identity; its read-only namespace/network restrictions do not remove all root authority.

The actual shared-helper/registry hashes are pinned. Keep the complete Git checkout. Native source resolves its installed prefix; it has no operations-workspace or absolute production-library fallback in a fresh prefix. No credentials, histories, healthy snapshots, addresses or site profile are bundled.

## Fresh placement

Prepare the [base controller](../../README.md), local producers, reader permissions, Python/systemd/nftables and an existing MON. Fresh placement starts/enables/applies nothing, uses loopback and refuses existing source/profile/policy except exact protected shared dependencies:

```sh
set -e
python3 -B -m unittest discover -s implementations/phoenix-clean-install/providers/metrics -p 'test_*.py'
cd implementations/phoenix-clean-install/providers/metrics
umask 077
install -d -m 0700 /root/phoenix-provision
cp settings.example.json /root/phoenix-provision/control-metrics.json
chmod 0600 /root/phoenix-provision/control-metrics.json
```

Replace the state-directory placeholder locally; keep loopback. Substitute the actual private management monitor address in the following command. The installer validates it as RFC1918 and renders only the exact source-allow/drop template:

```sh
sudo python3 install.py --profile /root/phoenix-provision/control-metrics.json --monitor-address '<MONITOR_IPV4_ADDRESS>'
sudo nft --check -f /etc/nftables.d/daemon-controller-metrics.nft
sudo systemd-analyze verify /etc/systemd/system/daemon-control-exporter.service /etc/systemd/system/daemon-controller-metrics-access.service
```

Stop if existing access policy differs, target/source identities are unknown, a required producer is missing or enabling the shared access policy would interrupt another exporter. Do not overwrite an existing table/configuration using this fresh path. After accepting those dependencies, deliberate activation is:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-controller-metrics-access.service
sudo systemctl enable --now daemon-control-exporter.service
curl --fail --max-time 10 http://127.0.0.1:9124/metrics
```

Loopback serves local acceptance only. After verifying the effective nft allow/drop policy and intended MON identity, atomically change only the protected bind and restart only this exporter:

```sh
sudo python3 - <<'PYCODE'
from pathlib import Path
from exporter_config import load
from install import write_helper
p=Path('/etc/daemon/control-metrics.json')
v=load(p)
v['bind_address']='0.0.0.0'
write_helper().atomic_json(p,v,0o600)
PYCODE
sudo systemctl restart daemon-control-exporter.service
```

On the accepted MON, merge [this one job](mon/scrape.example.yml) under its existing `scrape_configs` and copy the rule file into its configured `rule_files` directory. Fill the controller management-address placeholder locally. Preserve all other jobs/credentials/routes. On the observed layout, validate before using its existing reload mechanism:

```sh
sudo /opt/promtool check config /etc/prometheus/prometheus.yml
sudo /opt/promtool check rules /etc/prometheus/rules/daemon-monitoring-supervision.yml
```

A new MON installation, binary provisioning, full configuration merge/reload and downstream notification delivery were not accepted by this component proof. The current installed fixed job/rules were verified unchanged. Do not claim endpoint-up as proof of source freshness, security cleanliness or email delivery.

## Native acceptance and known-source upgrade

```sh
sudo python3 accept_native.py --state-dir /opt/daemon/state
sudo python3 upgrade_existing.py
```

Native acceptance installs into an empty owned prefix and reads actual current local producer data. It renders the current 22-contract metrics and serves a temporary owned loopback endpoint, then tests 404, malformed health, future observation and unrelated schema failure while retaining findings. It submits no production control and applies no nft policy. A synthetic private monitor address is only an unapplied fixture. Successful proof closes the listener and removes its prefix/source staging. Failed proof retains protected local diagnostics. This is existing-controller prefix proof, not fresh OS or full MON provisioning.

The known-source upgrader requires the exact previous/current worker/adapter, shared dependencies, existing units/access-file digest and active access table. It preserves that table, port, bind and scope; checkpoints replaced files; places a protected explicit profile and read-only sandbox; reloads the manager and restarts only `daemon-control-exporter.service`. Other applications, timers, agents and guests remain outside this procedure. Matching current source is a no-change return; unknown source/profile/policy stops. Its original source/config checkpoint remains private.

## Dated results, follow-up and rollback

Thirty-six component tests and six native cases passed. MON subsequently scraped the deployed sandboxed exporter at approximately 0.30 seconds per scrape, every 15 seconds with a 10-second timeout; source freshness was valid and all three original findings remained. The current access-file digest was unchanged. These are individual observations, not a load/capacity benchmark or malware-free certification. The broader three-phase/six-gate plan remains in progress.

For a failed fresh owned prefix, stop only its owned process before removing that prefix. Never remove production state/history/shared policy. For live rollback, stop only the exporter, restore original `exporter` and `metrics` bytes/modes/owners from the returned checkpoint, remove only matching newly created config/hardening/profile files indicated absent by its metadata, daemon-reload and restart that exporter. Keep original ACL/base units/shared sources and observation history. Check loopback and MON's real scrape after rollback. No firewall, host, credential or VM rollback is included.

## Later MON consumer and identity evidence

[Current consumer source, guarded ownership/identity changes and native reconstruction](../../../monitoring/mon-consumer/README.md) now supplies the thirteen-job/twenty-three-rule consumer configuration and exact adapter template/profile reconstruction. Its existing-MON prefix proof does not close the earlier full MON/base/binary/access-policy/notification or whole-environment rebuild/restore limits.
