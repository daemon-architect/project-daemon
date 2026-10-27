# Guarded Seerr updates

[Media system handbook](../../docs/infrastructure/media.md) · [Automation](../../docs/reference/automation.md) · [Acceptance](verification.json)

The requester is a native Seerr service on MEDIA-OPS-01, separate from Plex and the downloader. A new release is downloaded, built and tested under the restricted `seerr` account. Root only installs the sealed artifact and switches the existing service. This component contains the actual updater, root-owned compatibility profile, systemd schedule, transaction code and tests. It upgrades an existing deployment; it is not a complete media-host bootstrap.

## Why this implementation exists

The stock 3.5.1 dependency graph failed the production security audit. The reviewed profile updates vulnerable dependencies, keeps Babel on its compatible major, removes an obsolete optional SQLite build peer and adapts old email declarations to Nodemailer's built-in types. It does not disable the audit or suppress findings. The profile is bound to one tag **and the exact publisher archive SHA-256** in `profiles/v3.5.1/manifest.json`. An unknown future release receives no compatibility patch and must pass all normal gates. The lockfile, manifest, package inputs and compatibility source are included so the accepted dependency changes can be inspected and repeated.

The original updater stopped Seerr and copied its whole data directory. That directory contained legacy rootless container storage, including mounted virtual filesystems. The copy traversed build infrastructure and left the requester offline. The replacement checks the layout before downtime and snapshots only `settings.json`, optional `settings.old.json` and the SQLite database. It materializes any copied WAL into an integrity-checked standalone database. It never traverses `.local/share/containers`, `.config/containers`, `.config/systemd`, the old OCI review archive or logs. Unknown state paths hold the update before stopping Seerr. The excluded build storage remains in place; it is not silently deleted.

## Source and boundaries

| File | Responsibility |
|---|---|
| `daemon-seerr-auto-update` | Stable-release lookup, unprivileged build, production audit, test/build/native-library gates, sealing, AV and version checks, transactional activation |
| `profiles/v3.5.1/` | Reviewed, exact-source compatibility inputs; no credentials or runtime application configuration |
| `seerr_overlay.py` | Profile ownership/hash validation and non-following writes into unprivileged staging |
| `seerr_artifact.py` | Bounded regular-file copy, internal symlink validation, root-owned sealing and full reuse integrity check |
| `seerr_candidate.py` | Durable, schema-checked root-only provenance; survives replacement of transient daily status |
| `seerr_candidate.py` | Durable, schema-checked root-only provenance; survives replacement of transient daily status |
| `seerr_transaction.py` | Thirty-second application-state snapshot, durable transaction phases, database/config rollback and Proton supervision recovery |
| `seerr_service_health.py` | Bounded local API/settings readiness with expected version; no authenticated content is fetched |
| `daemon-seerr-auto-update.service` | Resource limits and `ExecStopPost=... --recover` after exit or interruption |
| `daemon-seerr-auto-update.timer` | Existing persistent daily schedule |
| `install.py` | Digest-guarded on-host source upgrade/checkpoint; optional native run; source rollback |
| `test_*.py` | Disposable profile, artifact, health and failure/rollback tests |

The build uses an observed digest of the official Node 22 bookworm-slim image, 2 GiB/1.5 CPU build limits, pnpm's frozen lockfile, production audit before/after pruning, upstream tests and SQLite/sharp checks. The exported runtime excludes `.next/cache`. A root-owned artifact is bounded to 150,000 entries, 2,000 MiB per file and 8 GiB total. Relative internal links are permitted; escaping/absolute links and special files are rejected. Reuse requires matching protected provenance and a full content/ownership/mode check, followed by a fresh full AV scan. Candidate provenance has a separate allowlisted receipt, so a failed later release lookup does not discard the staged build identity. Verifying and scanning phases are explicit. Candidate provenance has a separate allowlisted receipt, so a failed later release lookup does not discard the staged build identity. Verifying and scanning phases are explicit. The updater never overwrites an unexplained existing candidate.

ClamAV definitions must be at most 72 hours old. Infection, scanning errors/warnings and file/scan-limit signals hold deployment. Node downgrades are refused. Passing these gates is not proof that software has no unknown vulnerabilities or malicious behavior. The production audit is a dated dependency check, not a whole-network vulnerability clearance.

## Host prerequisites and installation

Verified platform: Rocky Linux 10.2, Python 3.12, systemd, an existing `seerr` account/service and rootless Podman environment, skopeo, curl, ClamAV and automatically refreshed definitions. See `verification.json` for the installed tool versions. Required local state:

- `/var/lib/daemon/seerr-auto-update`: root-only state/lock, private build errors and transactions.
- `/var/lib/media-automation/seerr`: service-owned settings/database with the reviewed layout.
- `/opt/daemon-seerr/<release>/node` and `app`: existing selected native runtime.
- `/etc/systemd/system/seerr.service.d/`: existing root-controlled drop-in directory.
- Existing media Proton gate and egress-guard services. No VPN credentials are embedded here.
- Existing private `CONFIG_DIRECTORY` environment pointing to application state. Preserve its root-readable runtime configuration; never copy it to Git.

Obtain the reviewed repository over its authorized path. These are exact component commands, run on the existing media-operations host:

```sh
cd implementations/seerr-guarded-updates
python3 -B -m unittest discover -s . -p 'test_*.py'
sha256sum -c SHA256SUMS
sudo sha256sum /usr/local/sbin/daemon-seerr-auto-update
# Replace the placeholder with that reviewed existing digest, not a guessed value.
sudo python3 install.py --expected-updater-sha256 '<CURRENT_UPDATER_SHA256>'
# Use the real native service, not a second manual updater process.
sudo systemctl start --no-block daemon-seerr-auto-update.service
sudo systemctl status daemon-seerr-auto-update.service --no-pager
```

The installer refuses active updates, source drift, unexpected service identity, unsafe paths and unreviewed state. It checkpoints every affected old source/profile/unit and reloads systemd; it does not restart Seerr. Production used an equivalent exact-source/checkpoint transport. The standalone installer has not been used to rebuild a fresh host. The timer is preserved, not silently enabled on a new installation.

Each run requires an already healthy requester and fresh verified Proton evidence. Build, sealing and scanning occur with the requester online. Only the release switch pauses the existing gate and Seerr. Its application snapshot has a 30-second deadline; startup/API readiness is bounded separately. The root-only journal records `prepared`, `stopped`, `backing_up`, `switching`, `starting` and `accepted`/`rolled_back`. A failure before switching restarts the old runtime without using an incomplete backup. A failed migration or interrupted switch restores the completed database/config snapshot and old release selection. The stop-post hook recovers an interrupted process using that journal. It never fabricates a fresh Proton lease.

Successful recovery restarts the existing gate timer and schedules a real gate run; the guard continues enforcing public egress. If snapshot integrity or runtime selection cannot be established, recovery holds rather than guessing or starting a potentially mismatched database/runtime. Check the protected journal immediately. This is a deliberate availability limit.

## Acceptance and routine operation

```sh
sudo systemctl is-active seerr radarr sonarr prowlarr daemon-media-proton-gate.timer
curl --fail --silent http://127.0.0.1:5055/api/v1/status
curl --fail --silent --output /dev/null http://127.0.0.1:5055/api/v1/settings/public
sudo python3 - <<'PY'
import json, pathlib
s=json.loads(pathlib.Path('/var/lib/daemon/seerr-auto-update/current.json').read_text())
print({k:s.get(k) for k in ['state','current','latest','deployed','health','finished_at']})
PY
```

Do not export the full state directory, database, settings, application notes or raw service logs. The routine observer consumes state/failure outcomes; the existing five-minute Enterprise observer and Phoenix Security coverage remain separate from the daily update schedule. A timer being enabled is not update acceptance. Open the deployed Seerr page and Phoenix's live coverage/update consumers to verify the actual application and record freshness.

Stop for stale egress/AV, failed audit/tests, incomplete scans, changed source/profile, unsafe files, unknown state layout, a Node downgrade, missing backup, failed database integrity or wrong served version. Preserve the existing good runtime; do not reset a baseline or suppress a security check to clear a failure.

## Rollback and recovery

For an interrupted transaction, run the existing stop-post path after checking the updater is inactive:

```sh
sudo /usr/local/sbin/daemon-seerr-auto-update --recover
```

This only replays a pending transaction. An already accepted release is not automatically downgraded later. A deliberate post-acceptance application rollback needs the selected private transaction journal, its completed `backup/data/manifest.json`, the matching old runtime and an approved maintenance window. Restore only the settings/database using `seerr_transaction.restore`, restore the journal's old drop-in, reload systemd, verify the old expected API version, then resume real Proton supervision. Do not restore the broad legacy container-storage copy. New requests since the snapshot are not present in that older database. Manual post-acceptance rollback is **not live-tested** and remains an operations gap; the failure/interruption recovery path is tested with real disposable SQLite state.

Source-only rollback is separate:

```sh
sudo python3 install.py --rollback /var/backups/daemon/seerr-install-REPLACE_WITH_CHECKPOINT
```

It refuses current source drift or a damaged checkpoint. Production transport checkpoints use their own exact-file manifest rather than this installer's layout; restore only their reviewed file set through the established administrative path, verify the before digests and reload systemd. Reverting updater code does not roll back an accepted Seerr database migration.

## Evidence and remaining reconstruction work

Fifty support tests pass. Seerr 3.5.1 passed native installation, database/config preservation and local TLS-proxy route checks; the switch took about 22 seconds. The ordinary observer independently dropped from four findings to three and the actual signed-in Phoenix coverage panel rendered on desktop/mobile. A direct headless Seerr browser from the management workstation timed out; end-user path/client-trust acceptance is not claimed. Fifty support tests pass. Seerr 3.5.1 passed native installation, database/config preservation and local TLS-proxy route checks; the switch took about 22 seconds. The ordinary observer independently dropped from four findings to three and the actual signed-in Phoenix coverage panel rendered on desktop/mobile. A direct headless Seerr browser from the management workstation timed out; end-user path/client-trust acceptance is not claimed. See [verification.json](verification.json) for dated build/runtime/deployment results, explicit failures and recovery, and actual UI limits. The tests cover backup timeout, failed migration, interruption, retained WAL records, tampered snapshots, unknown layouts, symlinks, special files, writable artifacts, content drift, hardlinks and idempotent recovery.

Fresh OS provisioning, the original native Seerr unit/environment, initial rootless Podman/subuid setup, private account/certificate material, service DNS/proxy policy and the Proton egress guard are external prerequisites. They are not reconstructed by this component. The wider Enterprise integrity reviews, inactive installed kernels, capture-loss and restore/rebuild acceptance remain separate. An isolated full-host rebuild and deliberate accepted-release rollback have not passed.
