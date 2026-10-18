# Dedicated iPad Phoenix dashboard

Deployed on 2026-10-18. The user identified a freshly erased iPad mini 4, 128 GB, at 192.168.2.51 on the Wi-Fi network.

Current configuration: the iPad reservation is 192.168.2.151 after resolving a confirmed duplicate at .6. Wi-Fi dynamic ranges are .2–5, .7–9, and .10–51. Only the Wi-Fi secondary .2–9 pool was split to exclude the reservation; other networks were untouched. The device stays on DHCP. Its current Wi-Fi private address must remain stable; changing or forgetting that identity requires updating the reservation.

Four native interface rules, before broad Wi-Fi permits, allow gateway DNS TCP/UDP 53, gateway NTP UDP 123, and Phoenix TCP 9400 at 192.168.80.23; then block other routed RFC1918 access from the iPad. Runtime PF expands DNS into two rules, so five compiled rules are expected. Public Internet behavior is unchanged. This is routed IPv4 control; same-subnet Wi-Fi traffic and IPv6 are not isolated by this policy. This is not a read-only Phoenix application role.

Verified: native firewall validation; live PF source/destination/port and block rules; complete RFC1918 table; native DHCP syntax and running service; generated reservation with no overlapping pool; unchanged unrelated configuration after canonical comparison. Config checkpoints stay protected on Cerberus. A chroot-path validation error caused an automatic rollback during the first activation; corrected validation uses /var/dhcpd/etc/dhcpd.conf. Final deployment passed. Earlier XML integrity checks correctly stopped before saving until option cloning was corrected.

DNS on 192.168.2.1 resolves phoenix.daemon.home.arpa to 192.168.80.23. Phoenix listens on TCP 9400. Its valid certificate has the target DNS SAN and is issued by the lab CA. An HTTPS request with the intended root CA returned 200 with certificate validation enabled. The generic management trust store does not include that CA; no TLS bypass is part of the device setup.

The public root certificate is prepared locally as daemon-root-ca.cer, excluded from this publication. Root certificate SHA-256: 9E:FA:2E:E6:4C:6B:9A:8A:39:09:7B:59:44:F5:CD:C4:87:15:F7:B0:C0:8A:31:99:AF:2E:41:5E:5C:F6:01:0F. No private key or credential is required for the iPad.

Device acceptance remains pending: transfer the verified public certificate to the iPad, install its profile and enable full trust in Settings > General > About > Certificate Trust Settings. Open https://phoenix.daemon.home.arpa:9400/#topology in Safari, verify no certificate warning and confirm Atlas loads. Apple guidance: https://support.apple.com/en-us/102390. Certificate installation and a real iPad browser test cannot be established solely by tests from management. No iPad-to-Phoenix connection was observed at verification time.

Encryption migration remained running with six tasks complete and BACKUP/MEDIA still active. This change does not alter storage, replication, WG1 configuration or the management computer.

Files: configure.php is the guarded one-time deployment; deployment.json and verification.json contain allowlisted receipts. It stops on an existing reservation/policy and is not a recurring automation. Raw configuration, MAC identity, DHCP leases, passwords, WAN/VPN addresses and tokens remain inside their original hosts and are not exported.

## Historical device correction (superseded)

The user subsequently confirmed the iPad was using 192.168.2.52. Its active lease and neighbor identity matched each other but differed from the earlier .51 identity. The reservation now binds that confirmed device to .52, and all four scoped rules use .52/32. The earlier .51 reservation and rule source are superseded. The dynamic pool excludes .52. Native DHCP and PF validation passed; five compiled rules (DNS expands into TCP/UDP) and the generated fixed address were verified. Authentication was not changed. No sign-in event or active Phoenix connection from .52 was observed during verification, so successful iPad browser login remains pending. See correct-reservation.php, reservation-correction.json and correction-verification.json. Original deployment receipts remain historical.

## Current user-selected reservation

The user selected and confirmed .6. align-user-reservation.php preserved that reservation and its identity, aligned all four existing dashboard rules to .6/32, and excluded .6 from the Wi-Fi dynamic pool. Canonical configuration comparison confirmed unrelated settings were preserved. Native validation passed; independent verification confirmed the generated fixed address, no overlapping Wi-Fi pool, four configured rules, five runtime rules, and a running DHCP server. Authentication remains unchanged. The user reports access is open; authenticated Atlas rendering has not been independently verified. See user-reservation.json and user-reservation-verification.json. Earlier receipts describe historical addresses, not the current configuration.

## Duplicate-address repair

DHCP history proves a different client had received .6 before the iPad reservation. The iPad repeatedly accepted then declined .6. The occupant supplies no DHCP hostname or reverse-DNS name; its device type remains unknown. The guarded repair checked .151 was outside Wi-Fi pools, unreserved, nonresponsive and without a resolved neighbor, then changed only the iPad reservation and four rules. Native DHCP/PF validation passed and authentication is unchanged. User browser acceptance remains pending. Earlier .6 receipts are superseded. See fix-conflict.php and conflict-repair.json.
