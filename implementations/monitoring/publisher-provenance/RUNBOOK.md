# Deploy and operate publisher verification

[Component](README.md) · [Source manifest](source-index.json) · [Acceptance](acceptance.json)

## Prerequisites and deployment order

This is an upgrade for the established media application host and Phoenix controller, not a clean OS or complete Phoenix installer. Verified media runtime: Rocky Linux 10.2, Python 3.12.15; controller: Debian 13 with its existing read-only observer, authenticated API and R69.6 frontend. Required existing tools are systemd, nftables, ClamAV and its independently maintained signatures; Python uses only the standard library. No dependency package, container, new account or authentication method is installed here.

Sonarr, Radarr and Prowlarr must already use their established dedicated accounts, native service definitions, real `/opt/media-apps/<APP>` directories and explicit `-data=/var/lib/...` arguments. Their XML configuration supplies the existing API key, port and URL base; keys remain local. Fixed API contracts: Sonarr 8989/v3 at `/sonarr` or empty base, Radarr 7878/v3 at `/radarr` or empty, Prowlarr 9696/v1 at `/prowlarr` or empty. Connection identities, certificates, credentials, base applications and the existing Proton/UID guard are external prerequisites. [Existing Proton workflow](../../../automation/proton-activation/README.md).

The existing effective `inet daemon_media_guard` output policy must protect each application UID with its original ordered rules, private/loopback destinations, IPv6 rejection and a 45-second expiring online-UID set. The worker verifies that policy shape and runs network children as the protected account with no supplementary groups. Do not add root to the online set, broaden a rule or turn off the guard to make a fetch pass. Unknown policy changes require deliberate review; the auditor does not rewrite them.

Deploy producer → completed receipt → compatible probe → UI. Preserve the restricted Wazuh probe and existing guest-agent transports. No arbitrary command endpoint or new listener is introduced.

## Tests

From this component directory in the repository:

```sh
python3 -B -m unittest discover -s source -p 'test_*.py' -q
```

Expected: 72 tests, including 42 loaded from the existing sibling integrity-validation and collector-autonomy source. This checks traversal/symlinks, digest/release identity, mismatch categories, egress drift, bounded sanitized forwarding, reference retention and preserved forced-command/timer/observation semantics. Missing sibling source is a failure, not a skipped claim. Both repository documentation checks must also pass.

## Media-host installation

Use the existing protected root management path to copy only reviewed source/units. Record private checkpoints of any pre-existing paths, native definitions, owners/modes, current receipts, source hashes and AIDE baseline before editing. The acceptance deployment required the three target files to be absent; an existing deployment needs a separate reviewed upgrade diff.

Run on the media application host from this component directory:

```sh
sudo install -d -m 0700 /var/lib/daemon/app-provenance
sudo install -m 0700 source/media_provenance.py /usr/local/sbin/daemon-media-provenance
sudo install -m 0644 units/daemon-media-provenance.service units/daemon-media-provenance.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/daemon-media-provenance.service /etc/systemd/system/daemon-media-provenance.timer
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-media-provenance.timer
sudo systemctl start --no-block daemon-media-provenance.service
sudo systemctl show daemon-media-provenance.service -p ActiveState -p Result -p ExecMainStatus -p MemoryPeak -p CPUUsageNSec
sudo systemctl list-timers daemon-media-provenance.timer
```

A successful unit is a completed audit invocation, **not proof every application passed**. Read `/var/lib/daemon/app-provenance/current.json` locally and inspect every app row. Required actual results are the version, timestamp, publisher digest, antivirus pass, baseline flag and all five counters. `unavailable` and `review_required` must remain visible. Detailed relative paths stay in root-only `<APP>-details.json`; they are not Git/export input. An interrupted audit may leave a partial reference in private scratch; the next run removes only its own recognized scratch file before retry. It never promotes a partial archive.

The current reference cache is SHA-256-named and root-private. Matching archive digests are verified again before each scan/comparison. Stale signatures (>48 hours), low resources, a closed/unavailable egress path, unknown archive types, a changing installed version, malformed receipts or changed AIDE database stop or withhold the affected result. Do not suppress antivirus warnings or use a failed scan as a clean reference.

## Controller and frontend

Review the exact `source/automation_probe.py` diff against the current controller and retain a checkpoint. Exercise the candidate against all registered targets before replacing it. The new field is optional on hosts without this producer; on the media producer, missing/unsafe/stale receipt data remains explicitly unavailable. Raw details and arbitrary error strings are excluded.

Prepare the R69.6-to-R69.7 UI candidates from the actual deployed files:

```sh
python3 - <<'PY_OVERLAY'
from pathlib import Path
import sys
sys.path.insert(0, 'source')
from patch_provenance_view import patch_script, patch_index
base = Path('/opt/daemon/phoenix-next/web')
Path('command.js.candidate').write_text(patch_script((base/'command.js').read_text()))
Path('index.html.candidate').write_text(patch_index((base/'index.html').read_text()))
PY_OVERLAY
node --input-type=module --check < command.js.candidate
```

The overlay refuses an unexpected base. The supplied full probe already contains the exact bounded forwarding functions; `provenance_forwarding.py` is their reviewable patch input. `patch_probe` can reconstruct the probe overlay from its R69.6 base, but it is not a full controller installer. Check the supplied hashes and current registration/transport dependencies before deployment.

Atomically replace the approved probe and both reviewed UI candidates through the site's established deployment process, preserving each existing owner/mode and retaining a hash-checked rollback checkpoint. Refresh only the existing observer:

```sh
sudo systemctl start daemon-autonomy-observer.service
sudo systemctl show daemon-autonomy-observer.service -p Result -p ExecMainStatus
sudo systemctl list-timers daemon-autonomy-observer.timer
```

No API, proxy, media application or host restart is required. The new script asset query and visible release must identify R69.7. Keep the historical R66 source snapshot explicitly historical.

## Acceptance and routine operation

Require a real native unit completion, not only standalone Python tests. Verify its result/exit, daily timer enablement and future deadline, correct installed source hashes, fresh per-app receipts, actual loopback APIs and unchanged AIDE baseline hashes. Confirm a later five-minute observer cycle and independent MON's 19-source supervision. Do not restart a healthy producer just because it successfully reported a security finding.

In Phoenix open Assets → Security coverage → Unattended operation, then the finding details. Verify one publisher panel for Media Ops, three exact app/version rows, matching/missing/different counts, per-app dates and explicit limits. Check desktop/mobile layout, retained expanded state and JavaScript errors. This view uses the existing API/observer cadence, not a browser-triggered scan. Investigate a new difference through root-private details; do not delete or replace an installed file automatically.

The worker is scheduled daily at 07:10 UTC with up to five minutes jitter and persistent catch-up. It normally reuses its three reference archives and refetches small public release metadata. Old unpinned cache archives age out after seven days; current and last detailed results remain pinned. Cache exhaustion fails visibly rather than deleting application data. Native monitoring discovers the timer independently of Phoenix. Actual cold-boot catch-up, a live application update/rollback and seven-day absence acceptance were not exercised in this component.

## Failure and rollback

A scan-time/size/recursion limit is incomplete inspection, not a passed antivirus scan and not automatically a confirmed infection. The initial default-time trial was withheld; native acceptance used an explicit bounded scan-time setting with all limit alerts retained. A genuine detection or hash difference requires private evidence review and containment proportionate to the affected scope; this component never self-authorizes an application replacement or an AIDE baseline reset.

To withdraw scheduling, disable only the new audit timer. If its own read-only audit is running, wait for completion or stop only that named audit service:

```sh
sudo systemctl disable --now daemon-media-provenance.timer
sudo systemctl stop daemon-media-provenance.service
```

Restore only hash-matching checkpointed controller probe/UI/index files together, then obtain a fresh existing observer receipt. Preserve later unrelated edits. If the three producer files were absent before deployment, remove only those unchanged worker/unit files after stopping the audit and reload systemd. Preserve private cache/receipt evidence for review; do not erase applications, media, backup data, antivirus signatures or AIDE databases. Account passwords, protected management routes, firewall policy and application auto-update settings are outside this rollback.
