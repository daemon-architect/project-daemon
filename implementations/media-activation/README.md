# Coordinated media security-update activation

> Subsequent acceptance, October 23: the native unattended media window and newer installed-kernel activations are complete. [Current source, runbook and dated verification](../media-kernel-remediation/README.md). Earlier measurements below remain historical.


Plex activation was already accepted. The two remaining guests—download and media operations—have now been gracefully rebooted sequentially and accepted. Current distribution evidence reports no reboot required on either guest. Phoenix Updates shows zero confirmed pending reboots; this does not imply every core host has complete activation evidence or every package is current.

## Dependency-aware sequence

1. Verify the current protected recovery permit using `/usr/local/sbin/daemon-update-permit`; stop if it fails. Check the existing security-update service is inactive.
2. Use authenticated application APIs to confirm no Plex playback, no SAB queue, no torrents/transfers and no active Radarr/Sonarr commands. Wait for library-safety/import jobs rather than terminating them.
3. Verify the exact Proxmox guest identity with `qm config "$VMID"`, using the independently verified inventory. Do not guess IDs or reboot the host.
4. Record the guest boot identity privately, then request `qm reboot "$VMID" --timeout 120` on Forge. Do not add force-stop fallback. Wait for a new boot and verify it before proceeding to the next guest.
5. Check `dnf needs-restarting -r`, running kernel and required service states. A boot response alone is not acceptance. Inspect `LoadState` as well as `ActiveState`; an absent unit can otherwise look like a harmless inactive oneshot.
6. Access the mounted directories read-only and inspect all `findmnt -J -T "$MOUNT_PATH" -o TARGET,FSTYPE` results. These paths use an autofs trigger over virtiofs; the first autofs entry alone is not evidence of the data filesystem. Both real virtiofs mounts were verified, with zero failed units.
7. Verify service APIs and enforcement dependencies before considering activation complete. Refresh the existing controller `daemon-internet-update-control.service`, then check the authenticated Updates page.

The downloader was activated first. Its loaded Proton guard/policy, egress lease, firewall, tunnel, Wazuh and downloader services were active afterward. Media operations waited for its safety worker to finish; Radarr, Sonarr, Prowlarr, Seerr, nginx, Wazuh and its own egress guard were active afterward. No shared hypervisor, storage or firewall reboot occurred. No force stop, password change, policy bypass or automatic reboot schedule was introduced.

## Endpoint and readiness corrections

The torrent status probe initially assumed an HTTP listener and the historical `Ok.` login body. The actual listener uses HTTPS and its successful authenticated login returned HTTP 204. The corrected probe uses the existing internal CA explicitly, keeps credentials and cookies in memory, and requires the subsequent authenticated JSON inventory query to succeed. It reports counts only. This was a verification-client correction, not a server password change or relaxed TLS policy.

A similarly named Media Ops egress unit does not exist on the downloader. The final check used the downloader's actual loaded protection services. Early startup observations included inactive applications; acceptance waited for dependency-ordered startup and real HTTP checks. These intermediate observations were not declared successful.

## Verification limits and recovery

See verification.json for dated evidence and browser checks. APIs returned HTTP 200 for the four media-operations applications; authenticated downloader queues were idle and reachable. This is not a new playback, download/import or adversarial egress-leak test. Existing guards were preserved, not bypassed to obtain green status. Future unattended update execution remains separate acceptance.

If activation fails, stop the sequence, inspect the specific mount/service dependency and preserve protected logs. Use the established verified recovery copy only after diagnosing the failure; do not automatically roll back application databases or start a duplicate guest. Existing validated recovery material remains available. Configuration scores are still 51–57% on the seven recently remediated hosts, so security hardening remains unfinished.
