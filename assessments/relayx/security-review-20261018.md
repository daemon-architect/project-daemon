# RelayX security review — 18 October 2026

Read-only live observation: CRS354, mipsbe, RouterOS **7.24.2 stable**. No switch settings, packages or power state were changed. No exploit test was performed.

| Issue | Required attention | Fixed stable version |
|---|---|---|
| CVE-2026-67278 | Certificate/SSH host-key verification correction was incomplete in the installed release | 7.24.3 |
| CVE-2026-16347 | Vendor lists a failed-login-delay correction after the installed release | 7.24.3 |
| CVE-2026-103903 | WinBox privilege escalation requires a valid low-privilege WinBox account; installed version is affected | 7.24.5 |

Sources: [MikroTik security notices](https://mikrotik.com/supportsec), [7.24.3 vendor release notes](https://forum.mikrotik.com/t/7-24-3-stable-is-released/273138), [7.24.5 vendor release notes](https://forum.mikrotik.com/t/7-24-5-stable-is-released/273494/1), [CNA record for WinBox issue](https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/2026/103xxx/CVE-2026-103903.json).

Management SSH, HTTPS and WinBox are enabled. Service-level source lists are unset, but ordered input rules scope management accepts by source and interface, followed by a terminal drop. No low-privilege WinBox-enabled group was observed. These reduce exposure but do not patch software. No container package, TLS-host rules or Dot1X server was observed. The CA-trust configuration advisory requires separate service/CA review; no comprehensive not-affected claim is made. Device flagged state was false, which is not proof of absence of compromise.

The vendor lists the WebFig underflow issue fixed from 7.24 and the September SSH/WebFig/bandwidth group fixed in 7.24.2, except the incomplete certificate fix above. Version evidence should not be confused with an active exploitation finding.

Recommended maintenance target: an appropriate current stable release **at least 7.24.5**, after checking the exact release and CRS354 regressions at maintenance time. Preserve management recovery, native configuration backups and VLAN/LACP/storage dependencies. Coordinate with active replication before reboot. Verify link negotiation, forwarding, management, telemetry and storage recovery afterward. Firmware auto-updates remain disabled by policy. High-priority manual maintenance is now in Phoenix Work queue.
