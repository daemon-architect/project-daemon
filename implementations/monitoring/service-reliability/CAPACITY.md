# Detection-volume correction — November 3

The existing normalizer correctly failed when its ten-minute point-in-time read hit the 2,000-record ceiling. The bounded service history contained 46 incomplete runs. This interrupted unattended workflow acceptance even though the observer's own five-minute schedule had no excessive gap. Increasing the observer interval or hiding exit 2 would conceal a genuine coverage gap.

A subsequent read of that same historical time window found 12,765 indexed detections. The original run's lower total and the later read are distinct observations; the later count is not proof all records were indexed at the original run time. Native comparison returned 2,000/12,765 with 100 records per page; the accepted correction returned 12,765/12,765 across 13 pages in 2.253 seconds. A first 500-record candidate still truncated the later window and was never deployed.

## Current source and limits

[Worker](argus-normalizer.py) · [PIT reader](argus_paging.py) · [Guarded upgrade](upgrade_normalizer_capacity.py) · [Regressions](test_detection_capacity.py) · [Aggregate evidence](capacity-verification.json)

The deployed batch size is 1,000, retaining the existing 20-page and 20-second per-stream bounds and twelve-second per-request timeout. The maximum is now 20,000 detections per stream per cycle. Deduplication retains 50,000 recent keys, covering both full bounded streams together with additional headroom. This matters: increasing query capacity alone could otherwise repeatedly emit records evicted from the former 10,000-key memory.

The two existing streams, ten-minute fixed windows, PIT/search-after tie-breaking, exact total checks, native credentials, append-before-cursor durability, consumer schema, explicit event IDs and disabled execution authority remain unchanged. Timeouts, failed shards, malformed responses, unavailable exact totals/cursors and failed context cleanup remain failures. Exceeding the new finite bounds still reports incomplete coverage and exit 2. This is improved burst capacity, not an unlimited ingestion or historical-backfill claim. Originals stay in Security Onion. The separate controller bridge has unchanged authority and incremental delivery behavior.

## Prerequisites and deployment

Use the [recorded platforms](platforms.json) and [base component instructions](README.md#runtime-prerequisites-and-order). This is standard-library Python on the existing Security Onion host; it installs no package, agent, timer, firewall policy or vendor update. Native query credentials and authoritative asset mappings remain local protected inputs. Build the base product and event-journal dependency before this component.

On the authorized workstation, from this directory:

```sh
set -e
python3 -B -m unittest discover -s . -p 'test_*.py'
sha256sum -c SHA256SUMS
```

For the existing matching Argus deployment, place the reviewed directory through the existing authenticated administrative channel, then run there:

```sh
sudo python3 upgrade_normalizer_capacity.py
systemctl show daemon-argus-detection-normalizer.timer -p ActiveState -p NextElapseUSecRealtime
systemctl show daemon-argus-detection-normalizer.service -p Result -p ExecMainStatus
```

The installer requires exact previous/current worker, paging-module and calendar hashes, protected regular root-owned sources and an idle worker. It syntax-checks the payload, verifies only the reviewed capacity/dedup changes, saves the previous worker in a private checkpoint and atomically replaces the source with preserved ownership/mode and fsync. Already-current source is a no-change result. Unknown sources, unsafe metadata or an active collection are stop conditions. Wait for the short current collection; never kill it. The ordinary 30-second timer loads the replacement. No restart, timer stop or daemon reload is needed.

For a fresh prepared base, use [the existing placement instructions](README.md#install-this-component-on-a-fresh-prepared-base) with the current worker and unchanged paging module/units/calendar. The legacy installer in `install_normalizer.py` is for its explicitly pinned pre-component source, not this already-installed update. Do not weaken a source guard to accommodate an unexpected site revision.

## Acceptance and rollback

Observe two successive ordinary scheduled successes, a future active enabled timer deadline, fresh complete exact totals, the expected native source digest and unchanged no-execution policy. The private `detection-current.json` and `detection-normalizer-state.json` contain local alert details; inspect them only inside the lab. Publish only aggregate counts. A healthy low-volume cycle alone does not prove burst capacity: the native historical read and synthetic 12,765-record repeated-cycle test provide that separate evidence.

All 32 component tests pass, including the five capacity regressions. They cover a former-limit failure, full high-volume traversal, continued failure above the new ceiling, deadline/context cleanup and no repeated emission from the larger dedup window. Existing schema, durability, wrapper routing and partial-failure tests remain. Actual scheduled native cycles passed without restarting inspection. Independent observation retained three security findings, reported zero workflow failures/unavailable hosts and all 39 functional checks passed. The downstream bridge had zero pending source bytes; all 18 recently acknowledged event IDs in the inspected receipt were present in Phoenix’s canonical journal, without exporting those IDs or payloads. No security finding was accepted merely to advance the observation window.

Rollback is limited to the worker. Disable only `daemon-argus-detection-normalizer.timer`, let any running collection finish, and restore `worker` from the exact checkpoint returned by this installer with its original root ownership/mode. Verify that the restored digest is `343ae4105b7f1ddbb8ff2097e792d5f7d9e0aefd5b8e8e061f512c221bbade8a`, then re-enable/start that timer. Preserve the feed, cursor, native documents and later evidence. The restored lower-capacity worker may correctly report the original burst limitation again. Do not delete checkpoints, reset baselines or restore unrelated appliance configuration.

This component's native deployment/coverage checks are verified. Isolated whole-environment reconstruction, separate remaining security reviews and seven-day unattended acceptance remain in progress under the [finite acceptance plan](../../../docs/runbooks/autonomy-acceptance.md).
