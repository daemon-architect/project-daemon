# Staged enterprise restart verification

This exercise follows the encrypted Arrakis production cutover. A clean restart tests native unlock and service startup; it does not simulate sudden power loss or prove application recovery from corruption.

## Dependency sequence

1. Confirm healthy NAS pools, available unlock keys, no running backup/replication jobs, local boot and EFI disks for running guests, and the enterprise-only autoboot inventory.
2. Pause the LOG archive copy and automount while leaving local ingestion running. Pause Forge scheduling and storage polling. Gracefully stop the three media guests. Disconnect NAS mounts without forced or lazy unmounts.
3. Restart Arrakis through its native middleware. Require a changed boot identifier, ONLINE pools and no locked datasets before proceeding.
4. Restart Caladan separately and require the same evidence.
5. Reconnect the original mounts, verify their source identities, restore scheduling and archive sync, and start media guests through their existing storage hooks and VPN guards. Verify application services independently.
6. Only then run the persistent Forge restart worker. It gracefully stops the expected guests, keeping controller and operations guests until last. It refuses to force a guest off. A failed guest shutdown aborts the host restart and attempts to restore the original guests.
7. The enabled boot verifier checks the changed host boot identifier, exact expected guest set and required storage mounts. This is infrastructure acceptance, not an application test. Independently verify Phoenix, monitoring, logging, certificates and media service health after reconnecting.

Cerberus and RelayX remain running to preserve management access. No firmware, routing, VLAN, password or firewall changes are part of this exercise. Range and Sandbox guests remain off.

## Actual implementation

- `forge_restart.py`: persistent host shutdown and post-boot readiness worker. The explicit guest allowlist must be reviewed against the target environment before reuse.
- `test_forge_restart.py`: tests unexpected-guest rejection, active-job rejection, no-force shutdown ordering and abort/restoration after a failed guest shutdown.
- Private runtime checkpoint: `/var/lib/daemon/environment-restart-20261020/` on Forge. It contains `host-plan.json`, the worker, and `host-status.json`. No credential is needed in these files.
- Systemd unit: `daemon-environment-boot-verify.service`, ordered after `pve-guests.service` and `network-online.target`, with a 1,000-second deadline.

The local NAS coordinator uses the established protected SSH transports. Its runtime mount checkpoint remains inside the lab. This package does not contain authentication material or a standalone credential bootstrap.

## Commands and acceptance

Run tests from this directory:

```sh
python3 -m unittest -v test_forge_restart.py
```

Inspect the installed boot verifier on Forge:

```sh
systemctl status daemon-environment-boot-verify.service
sudo cat /var/lib/daemon/environment-restart-20261020/host-status.json
```

After validating the local plan and completing the NAS/client gates, launch the installed restart worker as a detached native service:

```sh
sudo systemd-run --unit=daemon-environment-restart --property=TimeoutStartSec=4000 /usr/bin/python3 /var/lib/daemon/environment-restart-20261020/forge_restart.py restart
```

This command is disruptive. It stops the operations VM and controller before rebooting Forge. The plan records the original boot ID and is not reusable after that host restart. Do not rerun it blindly.

`BOOT_INFRASTRUCTURE_PASS` means the host boot changed, all expected guests are running, no unexpected guest is running, and required mounts are present. It explicitly leaves independent application checks pending. A timeout or `RESTART_ABORTED` requires inspection; do not convert it into success by editing the receipt.

## Failure and rollback boundaries

Do not force-unmount storage, force-stop guests, regenerate encryption keys, or switch production back to the retained original datasets. Those originals are read-only historical recovery copies and may no longer contain current writes. If a NAS fails to unlock, retain the stopped consumers and use the established protected recovery procedure. If a guest shutdown fails, the worker attempts to restart the original guest set and restarts the scheduler; failed restoration is recorded explicitly. A physical host that cannot boot requires console or independent management access.

Removing the optional boot-verification unit does not undo any storage migration. Keep the local receipts before retiring the one-shot verifier. The worker makes no persistent VM boot-policy changes.

## Autonomous application acceptance

`application_acceptance.py` runs on the controller three minutes after boot, with a bounded readiness deadline. Its protected local configuration supplies targets and required unit names; it contains no passwords or API tokens. Existing pinned SSH trust is required. It checks the Forge boot receipt, Phoenix, PKI, logging, monitoring, media units, Plex identity HTTP, and Security Onion running-container health. Wazuh and Git checks are explicitly limited to listener availability. These checks do not establish full agent ingestion, user playback or authenticated UI functionality.

The controller writes `/opt/daemon/state/phoenix/environment-restart-current.json` and adds the result to the existing Security Improvements summary. It does not render VM-running state as application success. A service that fails readiness retains a failure result rather than initiating uncontrolled restarts. Three additional tests verify that both infrastructure and application checks must pass.

Installed units: `daemon-environment-service-verify.timer` and `.service`. The timer is enabled for boot, with no periodic recurrence within the same boot. Retire these exercise-specific units after reviewing the retained results if ongoing boot verification is not desired.

## Final observed result — 2026-10-20

The coordinated restart completed. Arrakis and Caladan returned with ONLINE pools and automatic encryption unlock. Forge returned with all eleven expected enterprise guests and no unexpected guests. Three exclusive temporary-file write/flush/readback checks passed and removed their own files. Phoenix and issuing-CA DNS resolution and trusted HTTPS returned HTTP 200. A fresh native logger event was observed at LOG and indexed in Security Onion. Wazuh manager, indexer and dashboard were active; the native query reported twelve active agent entries.

Seerr required one automatic startup retry and then became ready without manual service intervention. Initial absence of the synthetic log event in the search index resolved as the post-boot pipeline settled. These observations are retained rather than presenting startup as instantaneous.

See `final-acceptance.json` and the bounded receipts in this directory. The earlier NAS-only receipt correctly records Forge acceptance as pending at that earlier stage. This was a clean reboot exercise, not a power-cut, backup-restore, TV-playback, or authenticated-browser acceptance test. Agent counts do not establish complete coverage. Network appliances were intentionally left running.

## Reboot-discovered Git identity drift and remediation

Strict SSH publication correctly refused a changed Git VM host key after boot. The VM guest-agent channel on the trusted hypervisor provided the actual host public key; it matched the key presented on the network. Only then was the stale pinned key replaced, retaining the old pin privately. Strict checking remained enabled and authenticated SSH passed.

The host key and cloud-init SSH semaphore were both generated during this boot, with two cloud-init instance records present. The installed cloud-init implementation supports `ssh_deletekeys`. The deployed `99-daemon-preserve-host-keys.cfg` sets it to false so refreshed instance metadata does not delete this installed server identity. SSH was not restarted, credentials were unchanged, and the current public key was unchanged by the configuration fix. A further reboot was not performed to retest this setting.

For an installed server whose identity has already been independently verified, deploy the included configuration with:

```sh
sudo install -o root -g root -m 0644 99-daemon-preserve-host-keys.cfg /etc/cloud/cloud.cfg.d/99-daemon-preserve-host-keys.cfg
```

This is an installed-server policy, not an image-cloning recipe. New cloned hosts must have unique host keys. Never bypass a changed-host-key warning or trust network key discovery alone; confirm the key through an independent trusted channel first. The previous pin stays in the private local restart checkpoint and is excluded from this package.

## Stable Git instance identity — root-cause fix and reboot verification

Further investigation identified the trigger: Proxmox's installed NoCloud metadata generator derives the instance ID from a SHA-1 of user-data plus network-data. The two cached Git instances differed in the user configuration. That changed the derived ID and caused cloud-init to rerun its per-instance SSH initialization. Credential values and cached user-data are not included in this evidence.

`fix_git_identity.py` assigns custom metadata containing the already active instance ID. It preserves the existing custom user-data reference and all other VM configuration, stores a private rollback checkpoint on Forge, regenerates the cloud-init drive, and refuses to overwrite existing custom metadata. The metadata snippet resides on the existing local snippets storage. Host-key preservation remains enabled inside the installed guest.

A subsequent graceful shutdown/start of Git alone completed successfully. `verify_git_identity.py` verified a changed boot ID, unchanged instance ID, unchanged SSH host-key hash, cloud-init status `done`, and no rerun of SSH initialization. This supersedes the earlier untested-reboot limitation for this fix. Source and bounded receipts are included; actual instance identifiers and host keys remain private.

Commands from the authorized operations workspace:

```sh
python3 fix_git_identity.py
# Installation is intentionally one-shot; an existing checkpoint requires review.
python3 verify_git_identity.py
```

The fix uses the established `tls_logging.host` transport and the trusted Proxmox guest agent. It does not change users, passwords, network configuration or application data. Clone/rebuild procedures must assign a fresh identity and unique SSH host keys to a genuinely new machine; do not reuse this installed VM's metadata for clones. Rollback restores the checkpointed `cicustom` value and regenerates the cloud-init drive; keep the preservation policy and verified identity intact unless a separately reviewed reinitialization is intended.
