# Plex stable update — 20 October 2026

Updated Plex Media Server from `1.43.4.10903-e5521bd8c` to official public stable `1.43.5.11029-6bf8af3f0` using the existing `daemon-plex-stable-update.service` and reviewed `plex_update.py` implementation.

No playback sessions were active. A completed approximately 16-hour-old VM backup was verified on the active Arrakis backup storage, and a local Proxmox VM disk snapshot was created before installation. The rollback snapshot excludes external media. The VM was not rebooted.

The updater downloaded only from the official Plex repository, verified RPM identity and signature, required current ClamAV signatures and a successful package malware scan, checked playback again, preserved local preferences, installed the package, and checked the running version plus authenticated API. Final service, installed-package/runtime version and media storage checks passed. No TV playback test was performed.

The broader update policy still has its migration maintenance hold. Its media backup probe looks only at the Caladan backup storage, where the Plex backup is older, instead of the newer Arrakis backup. This update used an explicitly authorized, host-bound short-lived permit after independent backup verification; the temporary permit was revoked afterward. Do not infer that general unattended updates are now unblocked. Reconcile recovery evidence and retire the obsolete hold as a separate dependency-aware task.

Receipt: [plex-update-20261020.json](plex-update-20261020.json). Secrets, viewer information and library contents are excluded. Rollback requires reviewing the retained pre-update VM snapshot and local protected preferences; do not automatically downgrade a migrated Plex database.
