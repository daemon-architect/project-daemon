# Repeatable media integrity evidence

**Verified 3 November 2026 UTC, Phoenix record E307.** Fresh comparisons found 766 Sonarr files and 760 Radarr files matching their retained publisher bundles. Prowlarr's 512 present runtime files matched; 242 absent updater files remain under review. No different, unreadable or unexpected application files were reported. All 49 missing boot paths from the original reports correlate with completed kernel-removal transactions: 21 on Plex and 14 on each other media guest. [Exact aggregate results and platform evidence](verification-20261103.json).

These results narrow the investigation. They do not authorize accepting a baseline, certify malware absence, prove every configuration change was authorized or explain every retired certificate/application path. The three original baseline hashes were measured unchanged. Original findings remain present.

## Inputs, trust and existing automation

The target media systems run **Rocky Linux 10.2 x86_64**, kernel `6.12.0-211.69.1.el10_2.x86_64` at acceptance. Use Python 3.11+ for `hashlib.file_digest`; the native DNF-history tool requires the distribution's existing `libdnf.transaction` module and SQLite database. The [platform receipt](verification-20261103.json) records the installed fallback kernels. Kernel replacements, guest rebuilding and fresh host installation are not performed by these commands.

The [existing publisher-review worker](../source/media_provenance.py) must match the pinned native SHA-256 in [SOURCE-MANIFEST.json](SOURCE-MANIFEST.json). Follow the [owner's deployment and dependencies](../README.md) first: protected application accounts/configuration, working local authenticated status APIs, the guarded official release fetch, retained digest-checked/previously scanned bundles and original AIDE metadata. Secrets remain in local protected configuration and process memory; they are not supplied on these commands' argument lists.

The existing `daemon-media-provenance.timer` remains enabled and active with a measured next deadline. It owns recurring reference audits. These additional diagnostic commands reuse its evidence; they add no timer, agent or installed service and do not change its schedule.

## Cached publisher comparison

[cached_review.py](cached_review.py) checks the existing worker's exact bytes before loading its functions. It requires a root-owned regular reference record, no group/world write access, matching application and four-component running version, a nonfuture reference no older than 48 hours, earlier successful reference-scan evidence and an unchanged-baseline flag. The retained archive's actual SHA-256 must match the publisher digest. File reads reject symlinks, unsafe types, size excess and identity changes. The pinned existing worker bounds archive expansion and compares actual installed files without executing archive contents.

Current local authenticated API checks occur before and after comparison. The archive identity and original AIDE baseline must remain unchanged. Application-version or reference changes return unavailable rather than reusing mismatched proof. The tool checks only loopback application status and local files; it downloads nothing. It explicitly labels the reference's earlier scan and says that a new antivirus scan was **not** performed.

The result separates runtime and updater files. An absent updater subtree returns `runtime_matches_updater_review`, never `all_files_match_reference`. Different, unreadable, missing runtime or unexpected files remain review findings. A successful complete byte match is limited to that reference/version, not whole-system authorization.

## Kernel retirement correlation

[kernel_history.py](kernel_history.py) opens the existing DNF history database in SQLite read-only mode. It selects kernel-core identities and item/transaction states, using libdnf's action labels. Only completed `REMOVE`/`OBSOLETED` records with both success states count. Exact version/architecture and recognized boot-file forms are required; BLS `.conf` entries are recognized only below `/boot/loader/entries/`. Unknown actions, failed/incomplete transactions, other versions and unknown suffixes do not attribute a removal.

The tool does not select stored command lines, user histories, comments, console output or credentials. Its output contains aggregate counts and package versions. It never deletes boot files, changes the selected kernel or accepts an integrity baseline. This is evidence correlation, not an isolated boot/restore test or proof for unrelated file changes.

## Run and verify

From a complete reviewed checkout on **Media Ops**, with its existing protected native prerequisites:

```sh
sudo nice -n 19 ionice -c 3 python3 -B implementations/monitoring/publisher-provenance/cached-review/cached_review.py
```

Run this on each of **Plex, Media Ops and Media Download**, with that host's existing AIDE/SQLite inputs:

```sh
sudo nice -n 19 ionice -c 3 python3 -B implementations/monitoring/publisher-provenance/cached-review/kernel_history.py
```

The source can be copied into a protected review directory on the target through established pinned management access; preserve the complete source and reviewed hashes. No secret site plan, operations-workspace import or installation wrapper is required. The commands write only their aggregate standard output. Keep any broader raw host logs/configuration local.

Expected for this dated acceptance: Sonarr/Radarr complete reference matches, Prowlarr runtime match with 242 updater omissions, and boot counts 21/14/14 correlated with zero unattributed boot paths. A different future release/reference is a new observation, not automatically this result. Stop for unsafe or stale references, changed source/version/baseline, unknown schema, unavailable status or unexpected differences; do not loosen the gates to reproduce these numbers.

From repository root:

```sh
python3 -B -m unittest discover -s implementations/monitoring/publisher-provenance/cached-review -p 'test_*.py' -v
python3 -B tests/verify_documentation.py
python3 -B tests/verify_system_documentation.py
```

Nineteen tests reject stale/future/missing reference proof, substituted versions, traversal, duplicate/unknown file states, unsafe reference files, boolean success claims and failed/unknown package transactions. The exact final tool hashes were exercised on the live hosts. A failed initial probe invocation and an initially incomplete BLS matcher were corrected before acceptance; no unavailable result was presented as a pass.

## Recovery and limits

These tools perform no production writes, installations or restarts, so there is no configuration cutover to undo. On failure retain the original finding and inspect protected evidence. Removing the local review source does not alter the native owner, timer, baseline or installed application.

Certificate-related retirements, site unit/configuration provenance, old hashed web assets absent from the current release and Prowlarr updater omissions still require analysis. Built-in updating is configured; its current setting and an earlier success-log marker do not establish the exact cause of every missing path. Remaining omissions are preserved for review. Broader isolated rebuilding and sustained unattended-operation acceptance remain in progress.
