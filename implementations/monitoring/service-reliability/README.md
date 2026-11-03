# Argus and Plex service reliability

An empty Plex watcher state file caused every scheduled check to fail, including its error handler. Argus had a failed Salt master after boot and a detection-normalizer timer stranded elapsed with no worker or next run. The fixes preserve playback and the existing detection bridge, and run on native schedules without a browser or assistant session.

[Source/acceptance](verification.json) · [Installed platforms and allocations](platforms.json) · [Boot recovery](../enterprise-boot-recovery/README.md) · [Observer calendar repair](../observer-calendar-recovery/README.md) · [Source-to-index evidence](../../enterprise-delivery-proof/README.md)

## Current high-volume acceptance — November 3

[Exact capacity source, guarded upgrade, commands, failures, rollback and native evidence](CAPACITY.md) supersede the initial query/dedup capacities and 27-test count below. The current component has 32 tests. A real historical burst now reads 12,765/12,765 records; original incomplete-coverage failures remain historical evidence. The two-stream read remains bounded and fails explicitly above its limits. The ordinary schedule and inspection processes remain unchanged.

## Owners and data flow

| Owner | Native implementation | Input → effect → result |
|---|---|---|
| PLEX-01 | [Watcher](plex-media-watch.py), [state store](watch_state.py) | Local protected account token, mounted library metadata and previous manifests → native Plex scan requests after the existing 55-second stability gate → private watcher state and existing Phoenix health collector |
| ARGUS-01 | [Normalizer](argus-normalizer.py), [paging](argus_paging.py) | Two existing Elasticsearch detection streams → normalized metadata with exact configured asset mapping → local canonical-feed file, dedup cursor and query-coverage receipt |
| CTRL-01 | [Bridge template](argus-bridge.py) | Existing pinned SSH read of the feed → bounded incremental read and explicit-ID dedup → Phoenix's event journal and bridge checkpoint |
| ARGUS-01 | [Native control retry installer](install_control_retry.py), [unit drop-ins](units/salt-master.service.d/80-daemon-boot-retry.conf) | Existing Salt boot services → bounded restart attempts and explicit mine-update ordering; no new daemon |

Plex scanning, import acceptance and playback are separate results. A requested scan is not proof of a title match. Detections are observations, not proof of compromise. Neither normalization nor the bridge enables automated execution or changes security authorization.

## Plex: recover tracking state without touching media

The failed file was zero bytes. Both the ordinary load and exception handler parsed it unconditionally. The worker now loads through `watch_state.py`; invalid JSON/structure can use a valid known-good snapshot, or rebuild observation metadata when neither copy is valid. The first rebuilt manifest must still pass the original stability gate before a scan is acknowledged. Failed requests retain prior applied manifests.

State remains under `/var/lib/daemon/plex-media-watch`, root-readable only. Invalid state is retained in one private diagnostic file; this is not a media quarantine. No media files are deleted, renamed or moved. Temporary writes are private, flushed and fsynced before replacement; the directory is synced afterward. One hard-linked last-good snapshot avoids writing each manifest twice. It is local recovery state, not an independent backup. Symlinks and group/world-writable state are rejected; reads/writes have a 32 MiB bound. A storage, permission or API problem still produces failure.

[The timer override](watch-calendar.conf) preserves one-minute checks with a persistent calendar trigger. It retries subsequent checks normally; it does not restart Plex. Actual native acceptance found successive successful schedules, a future deadline and unchanged Plex PID. Standard library acknowledgements are recorded without runtime manifests or media names. The deployed Plex evidence drawer showed fresh healthy indexing at desktop and mobile widths with no JavaScript errors. That browser check used an explicit TLS exception and does not prove certificate trust. Native Plex section metadata confirmed Movies and both standard TV libraries completed their scans. Client playback and exhaustive library-item verification were not repeated.

## Argus: preserve the actual detection consumer

The legacy normalizer is still consumed by CTRL's detection bridge. It was retained after tracing `/opt/daemon/argus/events/detections.jsonl` through the bridge into `/opt/daemon/state/events/events.jsonl`. Its existing schema, event IDs, authoritative asset resolution and no-execution fields are preserved.

The old query returned the oldest 100 documents from ten minutes. The repaired reader fixes one absolute window per stream, opens a point-in-time context, sorts with a stable shard tie-breaker, pages with `search_after`, uses updated PIT IDs and closes the context. Read time/page bounds remain explicit: 1,000 hits/page, up to 20 pages/stream, twenty seconds before starting another page, twelve seconds per native request. The original two stream names remain configured. Originals remain indexed in Security Onion; this feed is not a historical backfill.

Query timeout, failed shards, missing totals/cursors and unconfirmed context cleanup fail. If a bounded read is partial, its received records can be retained, but `coverage_complete` is false and the worker exits 2. It cannot silently report complete coverage. The native Security Onion wrapper already inserts the URI slash, so the adapter strips a leading slash; a double slash specifically broke PIT DELETE even when POST searches worked.

The [30-second calendar](normalizer-calendar.conf) rearms independently. Ordered dedup retains the most recent 50,000 keys instead of taking an arbitrary slice from a set. Events are flushed/fsynced before cursor replacement. CTRL likewise flushes its canonical append before saving its checkpoint, with durable atomic checkpoint writes. A crash before a checkpoint can replay an event; explicit IDs deduplicate it. This is not a claim of transactional exactly-once delivery or archive/retention acceptance.

Native acceptance read 221 detections across three pages in the initial ten-minute window. Twenty IDs sampled from the bridge's acknowledged source range matched Phoenix's actual canonical journal. No event payloads, context IDs, addresses or credentials are included in evidence. Inspection-container start times remained unchanged during the control recovery and feed repair.

## Native Salt recovery and its acceptance boundary

Security Onion 3.3.0 uses Salt 3006.19. Starting the failed native master restored one responsive grid minion. The vendor mine-update prerequisite was run for the confirmed single-node grid. The new master drop-in waits for network-online, retries on failure after thirty seconds and allows three starts within fifteen minutes. The existing boot highstate now explicitly wants/follows mine-update, with failure retries every two minutes and three starts within thirty minutes. Existing vendor commands, keys, passwords and production readiness checks remain unchanged. Healthy master and inspection processes were not restarted to install these policies.

An active master does not prove full highstate acceptance. The native configuration preview and final reconciliation have separate records. Salt 3006's HTTP state returns a test-only result in test mode; its waiting wrapper can repeatedly wait on that result. Diagnostic previews are not counted as successful production applies, and no diagnostic override is installed into the vendor package. Preserve real failures until the corresponding native result is verified. [Vendor Salt behavior](https://docs.securityonion.net/en/3/main/salt/) and [PIT pagination](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) explain the underlying mechanisms.

## Runtime prerequisites and order

Observed allocations, not claimed minimum hardware: Argus 16 vCPU / 64,096 MiB; Plex 16 vCPU / 16,384 MiB; CTRL 4 vCPU / 8,192 MiB, all on Forge-01. Argus runs Oracle Linux 9.8, system Python 3.9.25 and the vendor Salt Python environment; Plex Rocky Linux 10.2 / Python 3.12.15; CTRL Debian 13 / Python 3.13.5. Exact runtime observations are in `platforms.json`. All new code uses the standard library; no package or application upgrade is required.

Build base guests, native Security Onion/Plex, mounts/storage guards and controller event journal first. Plex must already have a protected valid account token in its native Preferences.xml. Argus uses its protected native `so-elasticsearch-query` curl configuration; do not copy it into Git. The bridge retains existing authenticated root transport and pinned SSH host keys. It is not a new restricted-access bootstrap. Native mounts, vendor products, account enrollment and PKI remain their linked prerequisites; this component is not a complete environment installer.

## Verify and upgrade existing matching components

From this directory, stop on any failed command:

```sh
set -e
python3 -B -m unittest discover -s . -p 'test_*.py'
```

PLEX-01, matching the recorded legacy watcher:

```sh
python3 make_payload.py plex | sudo python3 install_watcher.py
systemctl show daemon-plex-media-watch.timer -p ActiveState -p SubState -p NextElapseUSecRealtime
systemctl show daemon-plex-media-watch.service -p Result -p ExecMainStatus
```

ARGUS-01, matching the recorded legacy normalizer:

```sh
python3 make_payload.py argus | sudo python3 install_normalizer.py
sudo python3 install_control_retry.py
systemctl show daemon-argus-detection-normalizer.timer -p ActiveState -p NextElapseUSecRealtime
systemctl show salt-master.service -p ActiveState -p Restart -p StartLimitBurst
```

The one-time upgrade installers require exact reviewed old source and absent new module/drop-in destinations. An unexpected version is a stop, not permission to replace the guard digest. They save private rollback checkpoints. They do not run broad highstate or reboot guests. Check an idle bridge pass before its upgrade.

CTRL-01: render `<ARGUS_ADDRESS>` in `argus-bridge.py` into a protected local file using the already verified local management address. Keep that render outside Git. The before-source digest below identifies this site's accepted previous bridge; another site's changed address/source requires its own review, not blindly substituting a new digest:

```sh
sha256sum /opt/daemon/scripts/daemon-argus-detection-bridge.py
python3 make_payload.py bridge --rendered-bridge /root/daemon-local/argus-bridge.py --before-sha256 <REVIEWED_BEFORE_SHA256> | sudo python3 install_bridge.py
systemctl show daemon-argus-detection-bridge.timer -p ActiveState -p NextElapseUSecRealtime
```

## Install this component on a fresh prepared base

On Plex, install `watch_state.py` to `/usr/local/lib/daemon/watch_state.py` and `plex-media-watch.py` to `/usr/local/sbin/daemon-plex-media-watch`, root mode 0750. Install its provided service/timer under `/etc/systemd/system/` mode 0644 and its calendar as `daemon-plex-media-watch.timer.d/90-reliable-calendar.conf`. Create the private state directory mode 0700. Verify native storage and local Plex API before enabling the timer. Observe two stable checks and an actual scan result; do not manufacture an applied manifest.

On Argus, install `argus_paging.py` under `/usr/local/lib/daemon/` and the worker under `/usr/local/sbin/daemon-argus-detection-normalizer`, root 0750. Create `/opt/daemon/argus/{state,events,config}` root 0700 and render `assets.example.json` into its protected local assets map. Install service/timer and the calendar drop-in, then verify a complete native query before enabling normal scheduling. Do not run a copied asset map against unrelated addresses.

On CTRL, install the reviewed local bridge render at its documented path, root 0750, and retain the existing journal locking/ownership policy. Use its service and persistent calendar timer. Bootstrap SSH trust through an existing authenticated channel; do not disable host-key verification. After installing any units:

```sh
sudo systemd-analyze verify <ACTUAL_INSTALLED_SERVICE> <ACTUAL_INSTALLED_TIMER>
sudo systemctl daemon-reload
sudo systemctl start <ACTUAL_INSTALLED_SERVICE>
sudo systemctl enable --now <ACTUAL_INSTALLED_TIMER>
```

Replace those placeholders with the matching role's exact unit names above. Fresh whole-application bootstrap and power-failure acceptance remain outside this upgrade's evidence.

## Acceptance, failures and rollback

Twenty-seven isolated core tests cover corrupt/missing state, last-good preservation, unsafe state files, timestamp ties, multiple pages, rotating contexts, shard/timeouts, cleanup failure, native URI routing, partial-coverage failure, cursor-write failures, repeated delivery, explicit asset mapping and no inferred target/execution. They use synthetic data. The running native paths were also verified; no production failure was deliberately injected.

An initial verification caught a candidate dedup regression and a native-wrapper URI cleanup mismatch. Its timer was held until corrected tests and native acceptance passed. Publication contains the corrected implementation, not that intermediate candidate. Future deployment must gate on successful tests before mutation.

Rollback disables only the affected trigger and waits for its current oneshot; never kill an active scan or restart Plex to roll back the watcher. Restore the checkpointed worker and remove only the newly installed module/calendar drop-in; daemon-reload and restore the previous timer policy. Preserve private manifests and applied acknowledgements; deleting them can request scans again. For the bridge, restore its saved worker after an idle pass and retain its journal/cursor for investigation. Replayed IDs are expected to deduplicate.

Remove only `80-daemon-boot-retry.conf` from the two named Salt unit directories to undo retry policy, then daemon-reload and verify effective units. Do not restore an entire old Salt/NAS/firewall configuration, remove vendor prerequisites, reset security baselines or change authentication. Missing mounts, invalid state permissions, query/schema failures, unknown source revision, partial native coverage or incompatible compiled configuration are stop conditions with visible failure; none justifies bypassing a guard.


## Later October 28 native acceptance

The recovery limits above describe the earlier verification. [The ownership follow-up](../argus-native-ownership/README.md) supersedes its pending native-acceptance status and fifteen-minute master retry window: a genuine later 1,942-state native run, fresh mine update and targeted 35-state metadata apply were verified; the current master policy uses a five-minute start deadline and three starts within thirty minutes. Administrative ownership is now enforced through current-source overlays with a native five-minute guard. No new full highstate or reboot was performed. Existing verification files remain historical. The [November 2 environment-maintenance acceptance](../../maintenance/environment-update-restart/README.md) supersedes that earlier pending restart status; whole-environment rebuilding and sustained autonomous acceptance remain separate.
