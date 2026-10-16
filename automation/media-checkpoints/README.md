# Checkpointed media verification

[Project home](../../README.md) · [Operating runbook](../../docs/runbooks/media-verification.md)

These are the deployed importer and staging supervisor, verified against live SHA-256 values on 16 October 2026 UTC. They are implementation evidence, **not a standalone installer**. Do not execute their main functions on a workstation: the importer intentionally deletes rejected files under its configured download boundary, and the supervisor can start local workers.

The importer accepts completed X3 jobs, excludes active downloads and catalogued anime, validates paths, checks antivirus signatures, hashes video content, copies into a hidden staging directory and publishes an owned manifest after successful processing. Failed-file handling follows the operator's destructive cleanup policy; a failed scanner self-check stops cleanup. Files over the full-file scan limit fail policy rather than being declared clean. This policy is not a guarantee against malicious media.

## Why checkpoints matter

A destination filesystem can change metadata after a verified copy. Previously that drift caused completed work to repeat. The corrected logic accepts an unchanged verified identity; otherwise it hashes the entire destination and checks identity stability before saving the new checkpoint. A content mismatch requires a new copy. Mutation during verification is rejected. Time-budget exhaustion preserves partial progress for a later run.

The supervisor watches both scan and copy checkpoints, plus reclamation receipts. It distinguishes disabled schedules, missing mounts, active work, fresh completion, stalled progress and retry exhaustion. Recovery is limited to three starts per hour with ten minutes between attempts; a running worker is left to its native timeout.

## Offline verification

```bash
python3 -m unittest discover -s automation/media-checkpoints -p 'test_*.py'
```

Eight tests cover the fast path, metadata drift, content changes, mutation during hashing, mutation before checkpoint commit, symlinks, budget deferral and durable progress. Fixtures are temporary synthetic files; no downloader, library, network or antivirus operation is invoked.

## Scope and dependencies

`import.py` depends on protected local configuration, `sab_snapshot`, Sonarr, ClamAV, mounted storage and scheduler units that are **not bundled as a complete deployment**. `supervisor.py` also depends on the separate reclamation worker and its receipts. Neither source alone proves Plex indexed or played a file. The runbook describes those boundaries and the exact observed paths without publishing credentials or private media.
