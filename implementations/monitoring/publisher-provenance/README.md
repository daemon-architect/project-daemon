# Publisher-file verification in Phoenix

Current successor: [trust and reference recovery](../trust-and-reference/README.md) retains these checks and historical receipts, adds independently pinned native trust-policy comparison, and fixes the dependency-refresh/daily-verifier scheduling race. The canonical current collector includes that successor; the dated native hashes and acceptance below describe the earlier deployment.

AIDE reported many application paths without RPM ownership. That did not tell the operator whether a file belonged to the actual installed publisher release. This component compares the three native media applications with their exact official release archives, without installing the archive contents or running their code. Phoenix R69.7 exposes the dated per-application results through the existing integrity evidence path.

[Source and hashes](source-index.json) · [Exact deployment, operation and rollback](RUNBOOK.md) · [Dated native/UI acceptance](acceptance.json) · [Existing integrity evidence](../integrity-validation/README.md) · [Existing collector supervision](../collector-autonomy/README.md)

```mermaid
flowchart LR
    timer[Daily native timer] --> api[Installed version from loopback API]
    api --> reference[Exact publisher release]
    reference --> gate[Protected UID egress / SHA-256 / antivirus]
    gate --> compare[Bounded archive hashing / no-follow installed reads]
    compare --> receipt[Private receipts]
    receipt --> observer[Existing five-minute observer]
    observer --> phoenix[Phoenix Security coverage]
```

## What changed

[The native worker](source/media_provenance.py) asks only the existing Sonarr, Radarr and Prowlarr loopback status APIs for their installed versions. API keys remain in process memory and never enter an external request or receipt. The exact stable release and Linux x64 asset must match the publisher repository, tag, asset name, size and SHA-256. Downloads use the corresponding unprivileged application account through the existing fail-closed egress policy; root does not fetch around that policy. Every fetch revalidates the effective UID rules and timeout contract. IPv6 remains blocked as required by the existing guard. No firewall rule is changed.

Reference archives are root-private and immutable to the application account. Before comparison they pass a fresh-definition ClamAV scan, with archive limits and limit alerts enabled. The worker never executes downloaded code. Tar members are hashed in memory; absolute/traversal paths, symlinks, hard links, devices, duplicates and oversized input are rejected. Installed files are opened through directory descriptors with no symlink following, then checked for replacement/modification during hashing. Changed versions or reference identity fail the audit. AIDE database hashes are checked before/after and no baseline is written or accepted.

Separate counters preserve matching, different, missing, unreadable and additional files. Matching bytes do not establish metadata, historic authorization, current vulnerability status or absence of malware. Unknown input and incomplete scans remain unavailable, not clean. Application files, service configuration and media are never altered by this auditor.

## Unattended operation and resource limits

One root oneshot runs daily at 07:10 UTC, with up to five minutes jitter and persistent catch-up. There is no resident process, new listener or additional dashboard poller. Its timer is discovered by the existing scheduled-workflow observer. The worker has a one-CPU ceiling, 2 GiB memory ceiling, no swap, idle I/O, nice 15 and a 30-minute unit deadline. Admission requires at least 2.5 GiB available memory and 4 GiB free space before scanning.

Downloads are bounded at 256 MiB per archive; tar input at 10,000 entries / 1.5 GiB expansion. Antivirus retains its limit/encryption alerts and an explicit five-minute per-file scan-time bound. A first low-CPU trial hit the default scan-time limit. That was recorded and withheld; it was not waived or mislabeled as a malware detection. The installed native service completed with the explicit limits. Its measured CPU consumption was about 458 seconds and peak charged memory about 1.86 GB in that dated run; these are observations, not future guarantees.

The reference archive cache is capped at 2 GiB. Only recognized root-owned, single-link, unpinned reference archives older than seven days may be pruned. Current and last completed detail receipts pin their references even after a transient failed check. Unknown cache objects stop cleanup. No application, backup or media storage is pruned. The three current reference archives occupied approximately 306 MB.

## Operator view and verified outcome

Phoenix → Assets → Security coverage → Unattended operation → Findings and affected systems. Under Media Ops, **Publisher bundle verification** lists each application version, file counts, AIDE paths matching that reference and its own timestamp. The original three AIDE findings remain separate from successful workflow execution. Raw file names, credentials, command output and peer addresses are not forwarded. Invalid/future/stale receipts cannot acquire a fresh-looking result from the wrapper.

The native service and daily timer were deployed and checked on 31 October 2026. Sonarr: 766 matching installed files. Radarr: 760. Prowlarr: 512. Across all three, no installed file differed, was unreadable or appeared as an unexpected extra in this scope. All three reference archives passed publisher SHA-256 and antivirus gates. Prowlarr has 242 absent reference files, all under its bundled `Prowlarr.Update` directory; those remain counted for review.

The tagged publisher [update implementation](https://github.com/Prowlarr/Prowlarr/blob/v2.7.0.5723/src/NzbDrone.Core/Update/InstallUpdateService.cs) and [path helpers](https://github.com/Prowlarr/Prowlarr/blob/v2.7.0.5723/src/NzbDrone.Common/Extensions/PathExtensions.cs) locate the updater client within the newly downloaded-package sandbox. An absent live-folder copy alone therefore does not prove the built-in update path is broken. All three applications report built-in automatic updates enabled; this audit did not perform an update/rollback transaction or establish why the historical copy is absent. No updater files were restored. The omitted updater declares .NET 8.0.27, while Microsoft's [current .NET 8 download page](https://dotnet.microsoft.com/en-us/download/dotnet/8.0) lists a newer security patch. Publisher-byte matching must not be presented as a current-CVE assessment.

Desktop 1440 px and mobile 390 px checks confirmed R69.7, the actual three-app evidence panel, retained missing-file count, stable expanded details, no horizontal overflow and no JavaScript errors. Browser TLS was bypassed only for that visual automation; client certificate trust is not proved. No screenshots, reference archives, bulk file inventory or raw security events are published.

The existing Enterprise and monitoring scopes remain 12 registered Linux hosts and 19 reporting sources. All consumers passed candidate preflight. Thirty focused tests plus 42 preserved integrity, transport, scheduling and observation-window regressions exercise the new probe. The restricted Wazuh probe was preserved. Historic authorization, the three AIDE reviews, seven-day operation, actual application update/recovery and full rebuild acceptance remain separate work.


## Current bounded follow-up — 3 November 2026

[Fresh cached-reference and kernel-history checks](cached-review/README.md) publish actual repeatable commands, strict policies, nineteen tests and native source-hash acceptance. Sonarr/Radarr and every present Prowlarr runtime file matched; updater omissions stay under review. All 49 missing boot paths correlate with completed kernel removals. The existing recurring owner remains active; no duplicate schedule or baseline acceptance was added. Verified platform: Rocky Linux 10.2. Earlier results above retain their original scope/date.


## Native updater layout and signed package follow-up — 3 November 2026

[Deployed recurring context, R69.13 source, exact commands and evidence](../package-change-context/README.md) explain the bounded 242-file Prowlarr updater omission using pinned upstream move/mirror behavior and ordered successful logs, with all 512 installed runtime files matching. The existing triage owner also explains 175 retired CA paths on each media guest. Original complete-archive counts and AIDE findings remain; there is no baseline acceptance or blanket removal approval. The current `source/automation_probe.py` carries the strict aggregate context projection. Existing older source/receipts elsewhere retain their historical scope.
