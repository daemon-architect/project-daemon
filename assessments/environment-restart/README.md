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
