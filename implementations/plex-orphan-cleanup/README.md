# Guarded archive and Plex orphan cleanup — deployed R64

The operator can run **Archive & Plex orphan cleanup** from Phoenix's Plex workspace. A controller timer also runs every thirty minutes. The existing archive cleanup retains its own five-minute check schedule. This component adds deletion of stable, unmanaged video files absent from a complete Plex index, plus measured storage results. It does not delete files merely because a UI request fails.

## Actual deployment and ownership

| Role | Installed input | Destination / dependency |
|---|---|---|
| Plex | `plex_inventory.py`, `refresh.py` | `/usr/local/sbin/daemon-plex-orphan-inventory`, `/usr/local/sbin/daemon-plex-orphan-refresh`; local Plex API and host-local Preferences credential |
| Media Ops | `orphan_worker.py` | `/usr/local/sbin/daemon-plex-orphan-cleanup`; writable `/srv/media`, local Radarr/Sonarr catalogs |
| Controller | `coordinator.py` | `/usr/local/sbin/daemon-media-cleanup-coordinator`; established strict-host-key SSH to the three media roles |
| Phoenix staging broker | `action.py` | `/opt/daemon/phoenix/api/encrypted_cleanup_action.py`; existing authenticated POST `/api/v1/media/encrypted-cleanup` |

Plex keeps its read-only media mount. Removal occurs on the existing writable storage owner. Credentials remain on their owning hosts; no credential is embedded in these sources. The coordinator currently contains deployment LAN addresses; adapt them to the inventory before reconstructing elsewhere. This is a component runbook, not a complete clean Phoenix installer.

## Deletion policy

- Require complete, stable, paginated, nonempty video-library inventory, no active playback, valid mounts and inventory younger than 120 seconds.
- Hold on an unexpected inventory-count drop greater than twenty percent. Investigate the stored count before resetting any checkpoint.
- Preserve all Plex-indexed and Radarr/Sonarr-managed files. Hold while download/import queues or matching processing services are active or evidence cannot be obtained.
- A candidate must retain its inode/size/timestamps/link count across 24 hours, be at least 48 hours old, and have a completed library scan after its first observation.
- Reject symlinks, changing files, open files and multiple hardlinks; recheck catalog protection and file identity before unlink.
- Maximum ten removals and 100 GiB per pass; a file above this size limit remains held. Scan at most 50,000 filesystem entries. No non-video sidecars or directories are removed by this worker.
- Exclusive local locks prevent overlapping coordinator/worker runs. Refreshes are requested at most every six hours while candidates remain.

These controls reduce risk; absence from Plex alone is not proof that a file is unwanted. Permanent deletion was explicitly approved with these gates. Cleanup cannot restore removed content; recovery depends on independent backups.

## Operator evidence and storage

The panel shows candidates, removed files, logical bytes unlinked and positive filesystem free-space change. The latter is an observation, not proof of exclusive causation: concurrent writes, shared blocks and retained snapshots can change the result. No snapshots are destroyed. Cleanup does not promise a particular capacity increase.

The first deployed run found 132 candidates, zero eligible files and zero removals; 5,612,522,962,944 free bytes were unchanged. This is initial-run evidence, not proof of production deletion after the 24-hour gate. See [receipt](live-verification.json), [desktop](cleanup-desktop.png) and [mobile](cleanup-mobile.png). Screenshots captured 2026-10-24 from the deployed Plex page show aggregate information only. Live browser checks confirmed authenticated display, rejected unauthenticated POST (401), no JavaScript errors and no mobile horizontal overflow. The browser check used an HTTPS trust exception; it does not establish client CA trust.

Eight isolated tests passed, including actual unlink of a disposable confirmed orphan while retaining an indexed fixture. Run:

```sh
python3 -m unittest discover -s . -p test_worker.py -v
```

## Install / accept / operate

Prerequisites: Python 3, systemd, established controller-to-media SSH with verified host keys, existing Phoenix staging broker/API, writable Media Ops media mount, unchanged read-only Plex mount, configured local media catalogs and the existing archive cleanup unit. Do not enable this timer until these dependencies are verified and deletion policy approved.

Copy the above role-specific files as root with mode 0700 (broker module 0644). Install the supplied service and timer on the controller:

```sh
sudo install -m 0644 daemon-media-cleanup-coordinator.service /etc/systemd/system/
sudo install -m 0644 daemon-media-cleanup-coordinator.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-media-cleanup-coordinator.timer
sudo systemctl start daemon-media-cleanup-coordinator.service
sudo systemctl show daemon-media-cleanup-coordinator.service -p Result -p ActiveState
sudo systemctl is-enabled daemon-media-cleanup-coordinator.timer
```

The first pass must not remove freshly observed candidates. Inspect `/opt/daemon/state/phoenix/plex-orphan-cleanup.json` for aggregate results and `/var/lib/daemon/plex-orphan-cleanup/current.json` on Media Ops for the worker receipt. Hashed local deletion records reside beside it in `audit.jsonl`; candidate state is root-readable. If controller results are unavailable, inspect the worker receipt before concluding whether anything was deleted. Do not bypass age/scan holds to make a dashboard green.

The deployed health collector loads the aggregate into `orphan_cleanup` on the media pipeline API and marks evidence older than 3900 seconds stale. R64's frontend renders the result and existing manual action. Full frontend and collector source recovery remains separately tracked; these files do not independently reconstruct that interface.

## Rollback

Disable the timer to prevent subsequent scheduled work. Allow an active pass to finish before replacing code. Restore the checkpointed broker module and pipeline collector, restore the R63 web symlink and prior release metadata, then stop only the staging service so its socket reloads the previous module on demand. Preserve worker receipts for investigation. A code rollback does not reverse deletions. No Plex restart, writable Plex mount or snapshot pruning is part of deployment.
