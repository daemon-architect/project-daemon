# Enterprise SSH connection health and resource inventory

> Subsequent acceptance, October 23: the native unattended media window and newer installed-kernel activations are complete. [Current source, runbook and dated verification](../media-kernel-remediation/README.md). Earlier measurements below remain historical.


Verified October 23, 2026. This component contains executable deployment, independent verification, rollback and an allowlisted snapshot of sixteen selected Enterprise/recovery guests. It complements the fifteen-system OS/hardware inventory in [the privilege audit component](../privilege-module-audit/README.md).

## What changed

Seven Debian Enterprise systems now permit at most four authentication attempts per SSH connection. Five previously disabled peer-liveness probes now run every 300 seconds, with at most three unanswered probes. The Git/Ops systems retain their already tighter 120-second intervals. These probes detect unresponsive peers; they are not a general user-idle timeout. Existing root/key/password/PAM authorization, user/group restrictions, forwarding and pre-authentication capacity settings were compared before/after for global, root and operator contexts. They were preserved. Existing sessions were not terminated and no host was rebooted.

Three existing root-owned cron directories on each of Git and Ops were restricted to mode 0700. Other five systems already met this permission check. The helper does not install cron or create missing scheduling directories. Native systemd timers continue independently of whether cron is installed.

## Source and exact deployment

- `ssh_session_guard.py`: validates current effective SSH contexts, retains local root-only checkpoints, applies only the three named SSH settings and existing cron-directory modes, validates syntax/effective policy, reloads SSH and rolls back on failure.
- `verify_session_guard.py`: checks syntax, effective limits, unchanged authorization, the local SSH protocol, cron-directory permissions and active SSH/Wazuh-agent services. This does not prove every external client or a password login.
- `rollback_session_guard.py`: restores the original drop-in and directory modes using the exact local checkpoint.
- `collect_pve_resources.py`: reads selected PVE resource/network/storage fields without collecting notes, credentials, addresses, MACs or serials. It excludes Range/Sandbox guests. It does not discover operating systems in stopped guests.
- `guest-resources.json`: observed allocations, disk storage IDs, virtual NIC bridge/VLAN configuration, startup settings and status. A running guest is not automatically a required always-on service; recovery/offline roles remain distinguishable by name/status.
- `verification.json`: measured post-change evidence and before/after Wazuh SCA counts.

Copy the three SSH scripts to a protected directory on each approved target: MON, LOG, issuing CA, controller, Forge, Git and operations. On each host, sequentially:

```sh
sudo python3 ssh_session_guard.py
sudo python3 verify_session_guard.py
```

The deployment prints a checkpoint under `/var/lib/daemon/security-hardening/ssh-session-<timestamp>`. Record it locally. Verify a new authorized management connection before continuing to the next host. Stop if deployment does not report `changed: true`, verification fails, effective authorization differs, or a new management connection fails. Do not change password authentication or user authorization to work around a failed deployment.

On Forge, collect a new resource inventory with:

```sh
sudo python3 collect_pve_resources.py > guest-resources.json
```

This writes an allowlisted JSON snapshot; review it before publication. Guest configuration disk references identify storage dependencies but do not prove NAS unlock, backup health, mount availability or successful application recovery. Consult the storage/recovery runbooks and retain their acceptance gates.

Rollback on the affected host using its actual checkpoint, never a guessed or another host's directory:

```sh
sudo python3 rollback_session_guard.py /var/lib/daemon/security-hardening/ssh-session-<timestamp>
```

## Acceptance and limits

All seven hosts passed native syntax/effective-policy, local SSH protocol and agent/service checks. Fresh management operations succeeded after each reload; Git/Ops operational validation used their established guest-agent path, so direct SSH login from every client remains untested. The live independent verifier was run separately from deployment.

Fresh vendor SCA assessments report seventeen additional passing controls across seven hosts. Scores changed from 53 to 54 (Forge), 55 to 56 (controller), 55 to 56 (LOG), 58 to 59 (MON), 58 to 59 (issuing CA), 52 to 54 (operations), and 53 to 55 (Git). Vendor policies were not edited. These are partial configuration improvements, not a full compliance or vulnerability clearance. Audit-policy discrepancies, filesystem layout checks and role-dependent firewall/time-service checks remain separate work. All seven systems also report AppArmor enabled at runtime; that fact alone does not establish application-specific profile coverage.

The original password/authentication requirements remain intact. No firewall, Wi-Fi, VPN, appliance firmware, storage permission or media-library change forms part of this component. A complete clean-room environment rebuild has not yet been accepted.

The peer-liveness and attempt-limit behavior follows [OpenSSH's configuration reference](https://man.openbsd.org/sshd_config). SCA reporting follows [Wazuh's assessment configuration](https://documentation.wazuh.com/current/user-manual/capabilities/sec-config-assessment/how-to-configure.html).

## Naturally scheduled update acceptance

The native timers completed successfully on Plex, Media Operations and downloader on October 23. Media Operations started at 04:56:29 UTC and finished at 04:58:24 UTC, satisfying the previously pending next-window acceptance. No manual update execution substituted for the scheduled window. See `unattended-window-acceptance.json`. Newly installed kernel 6.12.0-211.67.1 still requires controlled boot activation; installation completion does not prove that kernel is running. `phoenix-score-acceptance.json` records authenticated verification that all seven updated scores appear in Phoenix without JavaScript errors.

## Service routing dependency

Read-only follow-up found a live, UID-scoped downloader tunnel in addition to the firewall's provider tunnel. The host management route and the downloader service user's route differ. No routing or VPN change was performed. Do not infer the service's egress path from a root-user route query or remove its protection based on its unit name. Reconcile this retained control with the intended routing architecture before a separate change.
