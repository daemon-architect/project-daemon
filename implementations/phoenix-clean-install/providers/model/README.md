# Rebuild the Phoenix evidence model

[Fresh controller](../../README.md) · [Source provenance](SOURCE-PROVENANCE.json) · [Observed production units](observed/daemon-phoenix-model.service)

The model is the data layer behind environment controls, dependency inspection, observed changes, recovery details and evidence interpretation. It joins eleven local producer snapshots, adds four bounded TCP listener observations, correlates exact firewall tuples and audit receipts, then writes a small JSON model for the authenticated API. Web requests read that cached result; they do not launch remote collection.

This is deterministic Python code, including statistical latency baselines and explicit evidence limits. It does not invoke a model-inference service. A responding TCP listener is not presented as application acceptance, a backup list is not proof of restoration, and a stale producer remains unknown.

## Files and deployment order

The eight source files in `payload/` are exact copies of the reviewed deployed implementation. Their original paths and SHA-256 values are in the provenance file. The production reference service runs as root; its observed drop-ins supply case post-processing and preserve a named web-reader ACL. The **fresh-host template** here instead provisions a dedicated `phoenix-model` identity with the `phoenix-web` reader group, a 0750 state directory and 0640 output. This makes the API's read dependency explicit without relying on an inherited ACL. The calendar timer provides a native future deadline every 30 seconds. These are candidate deployment changes, not a claim that production's unit has already changed.

Prerequisites: an accepted fresh Debian 13 controller with Python 3.13, systemd, the base Phoenix installer, the unprivileged web identity and `PHOENIX_DEPLOYMENT_MODE=read_only`. No new package or secret is needed. The installer refuses existing model files, units, state or service identity.

```sh
cd implementations/phoenix-clean-install/providers/model
python3 -B -m unittest -v test_model.py
python3 install.py
systemctl show daemon-phoenix-model.service --property=Result,ExecMainStatus,User,Group
systemctl show daemon-phoenix-model.timer --property=ActiveState,UnitFileState,NextElapseUSecRealtime
python3 verify_installed.py
```

The native verifier reads the actual API module as `phoenix-web`, checks installed source hashes and permissions, and waits for a later timer-generated result. It is intended for a fresh candidate whose upstream producers have not been provisioned; all eleven must remain unknown. Installing the model alone does not populate them.

## Upstream contracts

Every input is under `/opt/daemon/state/phoenix`. The model uses each producer's observation time, not the time a file was copied. Files over 8 MiB or invalid JSON are unavailable. The full schema consumed is expressed in the eight source files; producer installation and protected provider authority must precede live-data acceptance.

| Input | Current producer | Maximum age | Model use |
| --- | --- | ---: | --- |
| `defense-health-current.json` | `daemon-defense-health` | 720 s | Capture, collection, switch and detection canary observations |
| `cerberus-current.json` | `phoenix-cerberus-observer` | 180 s | Current bounded firewall/routing context |
| `feed-coverage-current.json` | `phoenix-feed-coverage` | 300 s | Indexed firewall tuples and request/completion receipts |
| `inventory-current.json` | `phoenix-inventory` | 180 s | Guests, observed network classification, disks, stores, shares and restore records |
| `services-current.json` | `daemon-service-directory` | 600 s | Service placement and actual listener observations |
| `media-pipeline-current.json` | `daemon-media-pipeline-health` | 300 s | Application delivery checks and bounded isolation observations |
| `proton-egress-current.json` | `daemon-proton-egress-supervisor` | 45 s | Existing tunnel-verifier and acquisition-gate evidence |
| `caladan-network-current.json` | `daemon-caladan-network` | 180 s | Storage-link and native recovery observations |
| `forge01-backup-current.json` | `daemon-forge01-config-backup` | 108000 s | Encrypted configuration-copy, integrity and coverage proof |
| `quorum01-current.json` | `daemon-quorum01-observer` | 180 s | Witness health observations |
| `quorum01-backup-current.json` | `daemon-quorum01-config-backup` | 108000 s | Witness configuration-copy observations |

The source also reads up to 60 existing operation-job records for indexed receipt correlation. It writes `current.json`, `snapshot.json` and `performance-baseline.json` under `/var/lib/phoenix-model`. The model service also runs the actual `daemon-phoenix-cases` post-step. It joins bounded Security Onion alerts, Wazuh observations, network samples, inventory and isolation-probe evidence into 15-minute cases. It adds flow/DNS context without claiming compromise or independent corroboration. Existing IOC results can annotate a matching case; the IOC runner remains a separate producer. No populated alerts or cases are included in Git.

Four source-defined management TCP probes run at most once every two minutes. The fresh unit permits only their four internal destination addresses; adjust source and matching unit policy together when rebuilding a different site. A disconnected test guest is expected to fail these listener probes. It still must produce an honest current model with unknown upstream evidence. This is not a speed test, source-side segmentation test, management-VPN test or application login check.

## Acceptance, failure and rollback

The [exact-Git cold installation](verification-20261101.json) passed 31 native base/broker/model checks and six real browser workspaces. All 100 core/model source files and pinned console assets matched Git. A real graceful reboot proved automatic API, broker, model and case recovery without manual starts; the acceptance checks passed again on the new boot. The owned guest and its credential-bearing seed were removed. Nine focused model/correlation tests also pass. Production's current model and upstream operational-provider acceptance remain separate.

Stop on a source digest mismatch, inaccessible source snapshot, output unreadable by the web identity, missing/frozen timer deadline or any missing source reported as current. Keep read-only mode until each upstream producer and operational authority has its own acceptance. Do not copy populated state, keys or credentials from a running controller into Git to fill a missing reconstruction input.

For rollback on the **new candidate only**, stop/disable `daemon-phoenix-model.timer`, wait for its bounded service to finish, then restore the prior candidate checkpoint or gracefully remove the owned test guest. Remove only the eight owned source paths and newly installed units if reverting this component independently. Do not run that deletion on production. No production address, service or firewall policy is changed by this installer.


The verifier now waits at most five seconds for an elapsed calendar tick to roll forward; it still rejects disabled/frozen timers and requires a later real automatic run. Three regression tests cover those transitions. A candidate whose service provider has been deliberately configured uses `python3 verify_installed.py --expected-current-source services`; every other source must remain unknown. The [service-inclusive acceptance](../service-directory/verification-clean-20261101.json) retains the original rejected verifier result and identifies the corrected verifier source separately from installed application source. No production schedule was changed.


The 1 November Atlas build exposed another real calendar transition: the native timer has an empty next-deadline field while its service is in `start-post`, even while model evidence advances. The read-only verifier now waits at most twelve seconds through an empty/due deadline; it still requires an active enabled timer, a real future deadline and a later actual automatic model run. Disabled/frozen/empty-forever deadlines fail. No deployed model schedule changed. The original rejection and subsequent corrected verifier acceptance are identified separately from the installed application revision.
