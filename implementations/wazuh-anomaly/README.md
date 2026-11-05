# Wazuh behaviour anomaly detection

November5 subsequent observation: both native models are running and latest confidence exceeded the configured0.7review threshold.13agents remain configured;12per-host entities plus the aggregate model initialized. Earlier learning receipts below are retained as dated observations. [Follow-up native aggregate evidence](../monitoring/trust-and-reference/verification.json). This is model confidence, not evidence of compromise or complete per-endpoint learning.

Two native Random Cut Forest (RCF) detectors supplement the Enterprise Wazuh rules. Phoenix Security coverage shows what each model consumed, whether it is learning, and the actual grades, confidence and feature values behind its status. These are statistical models running in the indexer, not an LLM, and neither a high grade nor a zero-alert count establishes compromise or safety.

## Deployed pipeline

`Enterprise agents → existing Wazuh rules → wazuh-alerts-4.x-* → exact Enterprise ID filter → native RCF → owned result aliases → internal review monitor → restricted minute observer → existing pinned Phoenix collector → Security coverage`

| Model | Input and purpose | Budget |
|---|---|---|
| Host activity | Alert count and mean rule level, categorized by `agent.name` | Two features, shingle eight |
| Severity and rule diversity | Mean/max rule level and distinct rule IDs over Enterprise | Three features, shingle eight |

The interval is five minutes, with two minutes allowed for ingestion. The observer runs every minute; its receipt expires after three minutes. An enabled job is insufficient: missing/stale/error-bearing results and confidence below 50% cannot become a healthy trained model. The UI distinguishes the 13 configured IDs from learned host entities. Appliance events forwarded by LOG contribute through their collector identity; this does not create native endpoint models for appliances. A low-volume endpoint may never initialize a useful individual model.

Failed logins were too sparse in the inspected seven-day history to justify a separate trained authentication-failure model. Existing Wazuh frequency/correlation rules continue. Volume/severity models also cannot identify every attack: deterministic attacks, quiet persistence, missing logs and expected maintenance require their own evidence and rules.

## Prerequisites and exact source

Validated against Wazuh manager/indexer/dashboard 4.14.9, shipped OpenSearch AD/Alerting/Job Scheduler/Security plugins 2.19.6.0, Rocky Linux 9, Python 3.9 and systemd. The indexer's compatibility root response says 7.10.2; it is not the installed engine/plugin version. The observed indexer has four vCPUs and approximately 8 GiB RAM and a 1 GiB JVM heap. These models initially used approximately 6 MiB model memory; this is an observation, not a capacity guarantee. No plugin downloads or extra detection stack were needed.

Required upstreams: supported installed Wazuh, authenticated Enterprise agents and mapped `agent.id`, `agent.name`, `rule.id`, `rule.level`, `timestamp` fields, a green indexer, and the existing root-owned forced health receiver `/usr/local/bin/daemon-wazuh-observe` with its `red` function. The existing controller minute collector must already receive that health response over pinned SSH. This component does not bootstrap those identities, Wazuh itself, or the whole lab. Their site provisioning and complete isolated reconstruction remain separate acceptance gates.

Local setup uses existing admin mTLS **only on the indexer**. The files `/etc/wazuh-indexer/certs/root-ca.pem`, `admin.pem`, `admin-key.pem` remain there. HTTPS to `127.0.0.1:9200` must pass CA and SAN verification; do not replace it with insecure TLS flags. Python's native `crypt` BLOWFISH support is required for machine-user hashes. Python 3.13 removes `crypt`; review and replace the hashing provider before moving this installer to a different OS/Python version.

| File | What it does |
|---|---|
| [policy.py](policy.py), [tests](test_policy.py) | Exact ID scope, native feature definitions, confidence/freshness/error interpretation |
| [setup.py](setup.py), [resume_setup.py](resume_setup.py) | Native validation, three owned machine principals/roles, detector start, result/lock templates, internal monitor; guarded partial-setup resume |
| [observe.py](observe.py) | Strict local TLS, read-only bounded results/profile/monitor calls, atomic receipt; observation failures exit nonzero |
| [retention.py](retention.py), [failure-path tests](test_retention.py) | Ordinary results older than 30 days, exact owned model/result prefixes including rollover history, max 10,000 documents per model/run and 25 requests/sec; preserve grade/confidence ≥70% |
| [install.py](install.py), [integration](integrate_receiver.py), [rollback](rollback.py) | Component install and fixed-receiver integration; stop/rollback without deleting original Wazuh logs or model evidence |
| [service/timer](observer.service), [retention service](retention.service), [retention timer](retention.timer) | Independent dynamic users, LoadCredential, read-only filesystem, loopback-only networking and resource bounds |
| [anomaly.js](anomaly.js), [anomaly.css](anomaly.css), [UI installer](patch_phoenix.py) | Current-position read-only evidence dialog, escaped feature/entity text, mobile layout; existing bundles/asset allowlist |
| [acceptance.py](acceptance.py) | Actual source-permission and native RCF tests using owned disposable indices outside live Wazuh source patterns; exact temporary role grant restored in `finally` |

## Credentials and permission limits

Setup generates new machine secrets locally under `/etc/daemon/wazuh-anomaly/`: `owner.json`, `observer.json`, `retention.json`, all root-readable 0600 in a 0700 directory. No human password, existing authentication policy, private key or agent enrollment secret changes. Never put these values in Git, Phoenix notes, command arguments or screenshots.

* Owner: native plugin-wide model/monitor authoring rights, read Enterprise alert indices with ID DLS, and index writes limited to the owned result prefix. It remains a privileged local setup credential, never sent to the controller or browser.
* Observer: native read/profile and owned result reads, no source-alert read. Actual source reads and detector stop attempts returned HTTP 403.
* Retention: read/CRUD only on the owned result prefix; no detector control.

Native AD/Alerting read permissions cover plugin metadata rather than enforcing a per-detector-ID metadata boundary. The observer code requests only its two configured models and data reads are restricted to owned result indices. Review native backend-role filtering before introducing other tenants or security environments into this indexer. The owner remains a privileged authoring credential; it is not a per-model limited operator.

Avoid a separate `*` metadata-permission entry: it was removed after permission testing exposed a scope problem. Metadata rights now sit in the same source DLS entry. The final ordinary-index fixture returned only the approved document, with the excluded document invisible. An earlier **hidden-index fixture did not enforce that DLS boundary**. Do not infer hidden-index isolation from the ordinary-index test. Live source-index settings were separately inspected and contained no hidden indices; normal wildcard detector queries and their explicit ID filters exclude those fixtures. Keep the owner credential protected, review any newly introduced hidden source indices, and do not treat DLS alone as the trust boundary. Exact query filters, index-level permissions, local credentials and the separate read-only observer remain independent controls.

The internal review monitor runs each minute and checks the last 15 minutes for grade ≥70% **and** confidence ≥70%. Its actions list is empty. It records internal review state; no external notifications, automatic blocking, endpoint isolation or malware verdict is implemented.

## Install in dependency order

Run from a reviewed checkout copied to the target host. Supply the protected site bindings separately. This is a component recipe for the prerequisites above, not a claim that a fresh lab has been rebuilt.

1. On the indexer, inspect versions, health and mappings using existing authorized local mTLS tooling. Confirm the native plugins and root certificate's loopback SAN. Stop on stale/missing history, incompatible mappings/plugins, non-green health or existing owned setup. Review service RAM/CPU budgets against the actual JVM.
2. Create a root-readable `/root/enterprise-anomaly-scope.json`, based on [the schema template](enterprise-scope.example.json), with **only the approved Enterprise agent IDs**. Placeholder values deliberately fail validation. Match identities against the current Enterprise inventory, not all Wazuh registrations by assumption.
3. On Wazuh:

   ```sh
   sudo sh -c 'python3 implementations/wazuh-anomaly/install.py < /root/enterprise-anomaly-scope.json'
   sudo systemctl is-active daemon-wazuh-anomaly-observer.timer daemon-wazuh-anomaly-retention.timer
   sudo systemctl status daemon-wazuh-anomaly-observer.service --no-pager
   sudo python3 /usr/local/libexec/daemon-wazuh-anomaly/acceptance.py
   ```

   Do not blindly rerun a failed installer. Inspect protected `setup-state.json`, native logs, owned resources and original service health. `resume_setup.py` accepts only an incomplete owned state and adopts matching owned models; completed setups are rejected. After a partial setup is completed, inspect and finish runtime integration explicitly—resume does not install units or the receiver patch.
4. The runtime reads `/usr/local/libexec/daemon-wazuh-anomaly/models.json`, generated from the newly returned native IDs, never copied from a live system. `StateDirectory` provides private service-writable caches at `/var/lib/daemon-wazuh-anomaly/current.json` and `/var/lib/daemon-wazuh-anomaly-retention/current.json` (systemd may back these under `/var/lib/private`). The forced receiver adds only bounded/redacted cache data; missing caches leave existing health/package protocols operational.
5. On the controller, apply the [UI bundler](patch_phoenix.py) **only to Phoenix R69.15**:

   ```sh
   sudo python3 implementations/wazuh-anomaly/patch_phoenix.py
   ```

   It backs up existing assets, produces R69.16, and refuses already-installed or later-release input instead of silently downgrading it. No new web route, HTTP request, backend authority or web-server restart is needed. Never deploy the raw source from a different site's historical dashboard.
6. Open Phoenix → Systems → Security coverage. Inspect both models, their input-window times, confidence and feature values. Verify the existing collector is current independently of an open browser. A model may correctly show **Learning**. Check desktop and mobile dialogs, outside-click close, ordinary navigation and the release label.

## Routine operations and stop conditions

```sh
sudo systemctl start daemon-wazuh-anomaly-observer.service
sudo systemctl start daemon-wazuh-anomaly-retention.service
sudo systemctl list-timers 'daemon-wazuh-anomaly-*' --all
sudo journalctl -u daemon-wazuh-anomaly-observer.service -n 30 --no-pager
python3 -B -m unittest discover -s implementations/wazuh-anomaly -p 'test_*.py'
```

Inspect logs locally; sanitize before exporting them. A timer retries observation each minute without restarting Wazuh or the VM. Retention errors replace the previous success with a fresh failed receipt and exit nonzero, including bootstrap/timeouts/partial errors. Retention retries are bounded to three starts per hour with a five-minute delay; its regular daily timer remains unchanged. The forced reader also checks the retention unit result and enabled/active timer, so a stopped/failed schedule cannot preserve a green historical success. Detector jobs use native Job Scheduler; a stopped/failed model remains visible as such, with no unbounded restart loop or manufactured healthy verdict. Timer enablement and one successful sample are separate from sustained acceptance. Scope is explicit configuration: enrolling a new agent does not silently broaden it. Reconcile IDs and model permissions/definitions through the same reviewed change workflow.

Stop and investigate stale evidence, source drift, a hidden source index, model errors, missing internal monitor, incorrect identity, rejected TLS or replica/unassigned-shard errors. Both new shared scheduler lock names have exact-name templates with one shard/zero replicas on this single-node deployment; only newly created, date-verified plugin indices were corrected. No old user-data indices were changed. Do not set global replica counts just to turn health green.

Ordinary results are retained 30 days, with bounded daily deletion. Confident anomalies remain for investigation and need eventual operator disposition; this is not an infinite-storage promise or a case-hold system. Existing Wazuh alert history and existing retention policies are untouched. Deleting result documents does not guarantee immediate filesystem reclamation; index segment merging is independent. The first accepted cleanup removed zero recent documents.

## Rollback and recovery

On a component installed by `install.py`:

```sh
sudo python3 implementations/wazuh-anomaly/rollback.py
```

It disables only owned timers/jobs and the owned monitor, restores the exact receiver checkpoint only if its installed hash still matches, and retains results, credentials and roles for recovery/review. If the receiver has subsequent changes, stop and rebase rollback rather than overwrite them. Restore the three frontend files from the UI install's root-private checkpoint together, after checking that no later UI change would be lost. No core services need restarting.

For the actual incremental deployment, separate dated root-private checkpoints exist for setup, permission correction, runtime, receiver and UI. Use the corresponding recorded checkpoint rather than assuming the combined installer ran historically. The combined fresh-component installer and rollback are published/reviewed inputs, **not a completed isolated fresh-indexer rehearsal**. Restarting the full VM/indexer and full-environment reconstruction remain unverified in this component receipt.

## Evidence

[Selected acceptance](verification.json) records native permission denial, the isolated positive RCF result, fixture cleanup, source scope/health and desktop/mobile checks. [Genuine Phoenix capture](screenshots/behaviour-models.png) shows the dated learning state; it is not a mockup or a permanent training verdict. Capture: `/#security-coverage`, normal view, no system focus, 1440-pixel viewport. Aggregate panel only; no addresses, identities, media, credentials or event bodies. Native query/result details remain local.

Primary API and semantics: [OpenSearch 2.19 anomaly API](https://docs.opensearch.org/2.19/observing-your-data/ad/api/), [native security](https://docs.opensearch.org/2.19/observing-your-data/ad/security/), [DLS](https://docs.opensearch.org/2.19/security/access-control/document-level-security/), [Wazuh indexer](https://documentation.wazuh.com/current/getting-started/components/wazuh-indexer.html). The old Wazuh blog's historical plugin-install example is not the deployed version and was not used to download obsolete software.
