# Scanner engine provenance

Read-only collection: 2026-10-24. This supplements the [scanner implementation](../phoenix-scanner-recovery/README.md) and [scanner UI](../phoenix-scanner-ui/README.md). No scan, download, installation, restart or template refresh was performed for this verification.

## Installed artifact identity

| Engine | Recorded version | Publisher repository | Installed binary SHA-256 |
|---|---|---|---|
| Nuclei | v3.11.1 | projectdiscovery/nuclei | `c49588140f357cbdddd5436dec11201953a4c5390faeec90777f9ee2cfd70251` |
| Trivy | v0.76.0 | aquasecurity/trivy | `1f889576636db0623539cb339df7d06c40ebf39e7919489eafa1160e29808f19` |

Fresh SHA-256 reads of both installed files under `/opt/daemon/phoenix-tools/engines/` match the preserved `/opt/daemon/phoenix-tools/engines/review.json` receipt. Version strings above come from that receipt; version commands were not rerun. This verifies identity against the receipt, not absence of vulnerabilities or current database freshness.

The receipt records publisher asset digest match, checksum-list match and antivirus exit 0 for each engine. These are historical acquisition checks, not antivirus scans repeated during collection. Archive hashes:

- Nuclei: `ea63d4ae232808cd7c6bc00d0142428e231fab59dae01042246097d195835ab6`
- Trivy: `e24b1c51293c1b15e4ba8d45bbc7891ba053f90278ec2698f3562c993e145fe7`

Template review records commit `d576b576fb0525d24c7d8650714c051c321ec17f` and a successful runtime signature check. This is a preserved maintenance receipt, not a fresh revalidation of every template. See the scanner bundle for the three-template selection and refresh implementation.

## Original acquisition procedure

[`historical_stage_engines.py`](historical_stage_engines.py) is the recovered original local implementation. It queries official GitHub release APIs, selects Linux amd64 archives, verifies asset and checksum-file digests, extracts only the named binary, and requires ClamAV exit 0. Outputs are held non-executable in `/opt/daemon/security-review/maintained-scanners`; it does not install them into the runtime engine directory.

Do not run it as an unattended installer or as proof of a repeatable build. It selects `releases/latest`, has no download-size ceiling, uses assertions for verification (unsafe under Python optimization), and lacks independent signature/attestation verification. Publisher checksums and API digests share the same distribution trust. Existing files may be overwritten in its staging directory. A scan cannot prove an artifact harmless.

## Rebuild boundary and next acceptance

The recovered source explains the observed acquisition process. A production rebuild still needs reviewed version-pinned release URLs, archive member validation, explicit verification errors independent of optimization, bounded downloads, current antivirus readiness, publisher signature/attestation policy, deployment ownership/modes and atomic promotion/rollback. Do not infer those controls are implemented by this historical script.

Verify pinned archive and extracted binary hashes before promotion; retain the prior runtime binaries and provenance together for rollback. Run the existing offline engine/worker checks, validate the restricted service identity and effective unit drop-ins, and perform an explicitly authorized isolated acceptance exercise before enabling target operations. Current production binaries were not replaced by this collection. Full clean-system rebuild acceptance remains pending.
