# Wi-Fi identity and network-scan assessment

[Implementation](wireless.py) · [Fixed Cerberus reader](wifi_observer.php) · [Guarded API](tools_api.py) · [Scanner](core.py) · [Worker](worker.py) · [UI](index.html) · [Installer](install.py) · [Rollback](rollback.py) · [Tests](test_wireless.py) · [Acceptance](verification.json)

Phoenix R69.15 adds **Investigate → Wi-Fi devices**, also available in Network scans. The operator can discover the configured IPv4 subnet, select known devices for connection-only port checks, open a scan, compare identity evidence at execution time against current Cerberus evidence, and save an assessment. Recognition, investigation, update-needed and accepted-risk decisions are operator assessments, not automated clearance or enforcement.

The deployed discovery checked 254 addresses and received 13 host responses; the contemporary DHCP/ARP/configuration view contained 19 known addresses. These counts intentionally answer different questions. Cached addresses are not online hosts, and silent devices are not proved absent. No actual device identities or scan-result data are included in this repository.

![Deployed Wi-Fi device evidence, with private device identities visibly redacted](wifi-device-evidence.png)

Captured from the actual deployed Phoenix view on November 4, 2026. The image shows current collection age, configured scope, binding confidence, explicit patch-visibility limits and review controls. Every device-name/address cell was visibly redacted before capture; no raw screenshot or personal identity is published.

## Data and authority

| Path | Producer / consumer | Meaning and limit |
|---|---|---|
| `/usr/local/libexec/daemon-wifi-observer.php` | Existing restricted Cerberus receiver | Only the explicitly configured interface, bounded ARP, ISC lease tail, reservations and enabled Unbound overrides. No free-form commands, DNS lookups or packet capture. |
| `/usr/local/etc/daemon-wifi-observer.json` | Root-private site setting | Native interface ID, supplied separately. No hostname guess selects an interface. |
| `/var/lib/phoenix-tools-catalog/wireless-current.json` | Existing minute observer → API/catalog | Three-minute freshness limit. IPv4 configuration, lease allocations and ARP samples retain their distinct provenance. |
| `/var/lib/phoenix-tools-catalog/wireless-history.sqlite` | Root observer → read-only scanner/API | Up to 90 days / 50,000 binding rows. DHCP validity intervals and bounded ARP samples; MAC randomization is not silently merged. Conflicting identities remain conflicting. |
| `/var/lib/phoenix-tools/reviews/reviews.sqlite` | Authenticated API | Optimistic revisions, separate revision-audit rows and no API deletion route. This is not a tamper-proof audit against root. |
| `/var/lib/phoenix-tools/results/<JOB_ID>.json` | Existing bounded worker | Exact command, timestamps, execution-time binding, observations and result state. Existing 30-day/200-result retention remains. |

The root-owned catalog exposes minimal scan targets. API and worker revalidate approved targets and freshness. Wireless subnet discovery accepts only the exact configured private scope and the discovery profile, at most 254 host addresses. Selected devices permit discovery, common TCP, web and administration-port profiles. Wireless NSE and version probes are rejected; no exploit, password attempt, firmware change, device quarantine, route or DHCP edit is performed. The worker remains unprivileged, rate-limited to 25 probes/second with a 180-second job deadline and existing stop controls.

`GET /api/v1/tools/wireless` exposes the snapshot; `/identity?ip=<WIFI_IP>&at=<UNIX_TIME>` answers time-specific attribution. `/results/<JOB_ID>` attaches scan/current identity and saved reviews. `POST /review` accepts exactly `job_id`, `ip`, `status`, `device_name`, `category`, `notes`, `expected_revision`. Existing Phoenix HTTPS/session/origin and administrator mutation guards apply before routing. A read-only controller denies mutations. Unknown fields/targets, unexecuted scans, invalid classifications and stale revisions are rejected. All text is escaped in the UI. Never enter passwords, API keys or other secrets into review notes.

ARP does not authenticate a physical device. A DHCP allocation does not prove presence. Reservations and DNS overrides are configuration; no override does not prove DNS is broken. This component does not inspect AP radio associations, IPv6, same-LAN traffic that bypasses the router, firmware patch status, encrypted payloads or all Security Onion events. Alert attribution requires the original local address and time; a translated WAN address alone cannot identify a client. No claim of wireless packet coverage follows from this inventory.

## Rebuild order and commands

Prerequisites: accepted [Debian 13/Python 3.13 Phoenix API](../phoenix-clean-install/README.md), the existing bounded Nmap worker/catalog and groups, native Nmap, SQLite in Python's standard library, and the accepted [fixed Cerberus receiver/host pin](../monitoring/cerberus-observer/README.md). Cerberus here is OPNsense 26.7.8_2 / PHP 8.5 with SimpleXML and active ISC DHCP. This reader deliberately does not mistake a retired Kea file for current evidence. A future DHCP-engine migration requires a new parser and acceptance before claiming lease coverage. ISC itself is EOL; changing DHCP engines is a separate protected-path migration.

Use the established pinned management channel to place this reviewed component on each target; it contains no SSH identity or site credential. On Cerberus create `/root/wifi-observer.json`, mode 0600, containing `{"interface_id":"<NATIVE_WIFI_INTERFACE_ID>"}` with the real native ID substituted locally. On the controller create `/root/wifi-scope.json`, mode 0600, containing `{"wifi_cidr":"<PRIVATE_WIFI_IPV4_CIDR>"}`. The installer rejects placeholders, broad/public scopes and unknown fields.

```sh
# Run on Cerberus, from this component directory, through authorized root maintenance.
/usr/local/bin/python3 install.py --role cerberus --settings /root/wifi-observer.json
/usr/local/bin/python3 install.py --role cerberus --settings /root/wifi-observer.json --apply
/usr/local/bin/php -l /usr/local/sbin/daemon-phoenix-observe.php
/usr/local/bin/php -l /usr/local/libexec/daemon-wifi-observer.php

# Run on the controller after accepting the existing base collectors/scanner.
sudo python3 install.py --role controller --settings /root/wifi-scope.json
sudo python3 install.py --role controller --settings /root/wifi-scope.json --apply
systemctl show phoenix-api.service -p ReadWritePaths
systemctl show phoenix-tools.service -p IPAddressAllow -p User -p NoNewPrivileges
systemctl status phoenix-cerberus-observer.timer phoenix-tools-catalog.timer
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

The two calls without `--apply` only print paths. The deliberate installation checkpoints affected source/configuration, validates Python/PHP, preserves original owners/modes, and refuses unexpected/already-extended markers. It does not bootstrap the base API, unrestricted SSH or firewall access. Inspect the plan and target versions first. Later systemd drop-ins can reset write paths; `zz-wireless-reviews.conf` must remain after the isolation reset, and the installer checks the effective result before restarting the API. The catalog history needs only root writes and existing group reads. Reviews receive a separate web-owned 0700 directory, not write access to scanner code or result files.

Deploy the matching versioned browser assets using the base Phoenix build inputs; R69.15's complete source is also in that payload. The installer in this component is deliberately an observer/scanner component, not a second Phoenix installer. Fresh installations should begin read-only; enable operations only after the normal independent broker acceptance. Do not bypass that mode to make a screenshot appear successful.

Acceptance: wait for a new minute observation; require `fresh:true`, correct configured scope and explicit partial/error flags. Sign in, select Wi-Fi, inspect an actual device, and confirm forbidden profiles are disabled. Intentionally stale identity data must disable wireless jobs on both API and worker. Through the UI run one approved subnet discovery, inspect its exact command/result/time binding, save a review, reopen it, verify revision/audit persistence, then leave a draft open across refresh. Verify an unauthenticated request is denied and a read-only API cannot mutate. Check desktop and mobile overflow/JavaScript errors. A missing response is inconclusive, not a vulnerability-free result.

Stop if source markers differ, the scope is wrong, the existing worker is busy, a required identity source is unavailable, base access is lost, the write boundary is overridden or the catalog cannot be accepted. Do not open a broad firewall path to force a test to pass. The installer records partial writes for controlled recovery rather than automatically overwriting unrelated files.

```sh
# On the same target, only with the exact returned installer checkpoint:
sudo python3 rollback.py /root/daemon-wireless-checkpoints/<CHECKPOINT_ID>
```

Rollback checks that each file still matches the component's installed digest, restores the checkpoint and original metadata, and removes only new component files. If later changes exist it stops for reconciliation. Histories and assessment records are retained. Recheck existing Cerberus/scanner/API consumers and the protected management path. Do not delete native authentication material, old alerts or original integrity findings.

The recorded deployed browser/worker/database path passed. The source-level isolated tests do not prove a fresh firewall installation or a complete restored environment; those existing parent acceptance gates remain open. This publication does not claim an unperformed full-environment rebuild.
