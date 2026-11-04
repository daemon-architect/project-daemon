# Media service files and startup order

The retained integrity reports contained local unit files that were not direct byte matches to recorded Git inputs. This bundle captures reviewed service/timer fragments, links identical files to existing implementations and recreates their role-specific wiring in a private staging directory. It covers the affected integrity cohort. Complete OS/application builds, other local units, user-session services, cron, credentials and application state remain separate inputs.

[Playback host](roles/plex.md) · [Requests and automation](roles/media-ops.md) · [Downloader](roles/media-download.md) · [Exact bundle](BUNDLE.json) · [Staging code](stage_units.py) · [Bindings](bindings.example.json) · [Tests](test_stage_units.py) · [Native proof](verification.json) · [Source manifest](SOURCE-MANIFEST.json)

| Role | Captured fragments | Site fragments staged | Vendor references | Exact matches to previously recorded source |
|---|---:|---:|---:|---:|
| Plex | 17 | 15 | 2 | 8 |
| Media Ops | 54 | 52 | 2 | 14 |
| Media Download | 36 | 34 | 2 | 9 |

All 101 site fragments were staged into owned empty directories on their actual hosts, matched current native bytes and passed native systemd verification with the existing prerequisites. Each owned prefix was removed. Six Elastic Agent/Endpoint references are observed vendor output; the staging program excludes them. Their lifecycle belongs to the supported agent installer and Fleet policy. No application, timer, privacy gate or vendor agent is started, enabled, stopped or installed by this program.

## What the files establish

The snapshot preserves configured startup dependencies, fail-closed acquisition guards, updater conditions, resource limits, drop-in overrides, integrity checks, certificate delivery, bounded restart rules and independent recovery schedules. Existing Git matches use both the native destination suffix and exact bytes, excluding explicitly historical source directories. The source reference in the bundle identifies that earlier repository comparison. Newly recovered files originate from the dated native snapshot and this publication; publishing current bytes alone does not establish historical authorization.

The original three integrity findings and original baselines remain. Current configuration validation passes on all three hosts, and the metadata checks report no world-writable regular files, unowned privileged/capability files, unexpected missing paths or unavailable metadata. Those results do not approve every historical change or certify absence of malware. [The original integrity work](../publisher-provenance/README.md) retains that distinction.

## Restore the wiring in a controlled order

Observed hosts run Rocky Linux 10.2 and kernel `6.12.0-211.69.1.el10_2.x86_64`. The role pages record actual guest-visible CPU/memory, systemd version, native paths, current loaded/enablement state and every source link. These capacities are observations rather than minimum requirements. Python 3.11+ and its standard library are sufficient to stage files; native validation additionally needs the accepted systemd and existing runtime prerequisites.

1. Provision and patch the target OS using the accepted platform procedure.
2. Restore the declared application accounts/groups, protected configuration, CA/certificates, mounts and actual worker/application binaries. Their exact paths are visible in each unit. **MISSING from this component:** full application/vendor installation and package caches, unaffected base units, protected site identity/configuration and user-runtime bootstrap. Follow the linked existing implementations; stop where their clean-build inputs are still absent.
3. Establish acquisition privacy policy before starting acquisition applications. The downloader currently has an active local provider tunnel. Plex and Media Ops have no corresponding local tunnel; their routing and host guards have different roles. This snapshot changes none of those paths.
4. Stage and inspect the exact role files using the commands below. Vendor reference units remain excluded. No existing output is overwritten.
5. On the prepared target, validate the staged effective unit set against its accepted dependencies. Apply only selected files through the existing protected configuration process, retaining checkpoints and refusing unknown existing differences. Run `systemctl daemon-reload` only after reviewing pending manager changes. Enable only accepted owners/schedules after dependency checks. Current disabled-but-running applications can be controlled by privacy/recovery gates; blindly enabling the whole directory changes their failure behavior.
6. Verify current application endpoints, guard state, source delivery, monitoring and later ordinary schedule receipts. Keep original integrity evidence and test real rebuild/restore acceptance separately.

## Exact staging commands

Use the complete reviewed repository checkout: existing source references are deliberately reused rather than copied into another component.

```sh
set -e
python3 -B -m unittest discover -s implementations/monitoring/media-unit-wiring -p 'test_*.py'
umask 077
install -d -m 0700 /root/daemon-unit-build
cp implementations/monitoring/media-unit-wiring/bindings.example.json /root/daemon-unit-build/bindings.json
chmod 0600 /root/daemon-unit-build/bindings.json
```

The downloader's address placeholder is a local service bind address. Fill it from the protected site inventory; keep real bindings out of Git. Empty binding maps are valid for roles with no placeholders. Unknown keys, command characters, noncanonical/non-unicast addresses and unresolved placeholders stop staging before output is created.

```sh
python3 -B implementations/monitoring/media-unit-wiring/stage_units.py --role plex --bindings /root/daemon-unit-build/bindings.json --output /root/daemon-unit-build/plex
python3 -B implementations/monitoring/media-unit-wiring/stage_units.py --role media-ops --bindings /root/daemon-unit-build/bindings.json --output /root/daemon-unit-build/media-ops
python3 -B implementations/monitoring/media-unit-wiring/stage_units.py --role media-download --bindings /root/daemon-unit-build/bindings.json --output /root/daemon-unit-build/media-download
```

Expected: 15, 52 and 34 staged site fragments, two vendor references omitted per role, zero service actions and `production_changed:false`. Files live under each output's `root/etc/systemd/system/`; `deployment-plan.json` gives exact source, native target and rendered SHA-256. The program verifies every source pin and relative path, refuses symlinks/traversal/duplicate targets/unsafe modes, requires a private owned parent and cleans only its newly created prefix on failure. It prints counts and scope, never binding values or rendered configuration. The protected plan's `matches_observed_native_bytes` describes the recorded site; a deliberately different valid bind address can produce a different hash on a rebuilt site.

For native syntax/dependency checks, use the private staged directory before the prepared target's normal unit search path and select only the required owners:

```sh
SYSTEMD_UNIT_PATH=/root/daemon-unit-build/media-ops/root/etc/systemd/system:/etc/systemd/system:/run/systemd/system:/usr/lib/systemd/system systemd-analyze verify --man=no daemon-media-provenance.service daemon-media-provenance.timer
```

Repeat for the explicit owners being restored; the native acceptance checked every owner represented in each role. This reads unit definitions and existing dependencies. It does not start a service. Native acceptance used existing host prerequisites, not an empty OS with newly bootstrapped applications. Staged fragments that depend on uncaptured base units require those earlier inputs first.

For one deliberately selected, reviewed fragment after its prerequisites and current target have been checked, the basic placement commands are:

```sh
# Preserve an existing target inside a root-private checkpoint before replacing it.
# Select the reviewed staged file and its declared mode; do not copy a whole role blindly.
install -o root -g root -m 0644 /root/daemon-unit-build/media-ops/root/etc/systemd/system/daemon-media-provenance.service /etc/systemd/system/daemon-media-provenance.service
systemd-analyze verify --man=no daemon-media-provenance.service
systemctl daemon-reload
```

This example restores a selected existing definition. It provides no authority to enable or run an unaccepted worker. On a live host whose source already matches, leave it unchanged. The native proof for this publication performed staging/verification only; no production placement from this bundle occurred.

## Current Seerr description correction

The base Seerr file described v3.5.0 while its active automatic-release drop-in selected v3.5.1. The base description is now version-neutral; fallback paths in the base remain distinct from the effective override. Exact comparison showed only that description changed. Native verification proved the running process started before the edit, the manager had the current definition and the effective v3.5.1 command remained selected. No Seerr restart occurred. An initial broad before/after receipt was rejected after the manager reload; the corrected proof uses exact source delta and process-start evidence. The rejected receipt and original root-private unit checkpoint remain local.

## Failure, rollback and remaining acceptance

Unsafe or changed source/bindings, a failed hash, missing runtime dependency, unknown existing target, failed native validation or changed privacy ordering is a stop. Keep the original finding and investigate; do not accept a baseline or remove a gate to make it pass. Source snapshots cannot replace protected credential, certificate, volume or application-state recovery.

A failed staging operation removes only its new output directory; production remains untouched. After a later deliberate deployment, restore only matching checkpointed fragments with their recorded root owner/mode, verify the actual effective set and reload the manager. Avoid overwriting unrelated later edits. Application restarts need their own dependency/availability checks. The description-only correction can be rolled back from its exact private `seerr-before.service` checkpoint; its process did not require restarting.

[Native evidence](verification.json) includes 101 exact staged/current matches, zero systemd parse/unknown-directive/missing-executable diagnostics, source/CLI hashes, cleanup, current configuration acceptance and the description-only proof. Twelve staging safety tests and a full-checkout contract covering every role/source hash pass. Root identity, application/vendor installation, all unaffected units, current-browser/base/MON/upstream assembly, isolated whole-environment restore, original integrity authorization, sustained security and the genuine seven-day/final audit remain unfinished. Overall Project DAEMON acceptance remains in progress.
