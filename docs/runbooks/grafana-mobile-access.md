# Grafana mobile access policy repair

Verified 2026-10-24. MON was running; Prometheus was healthy and Grafana served HTTPS on port 3000. Browser failure was not proof of a stopped guest.

## Cause and change

The appliance permitted local access from Wi-Fi and Home WireGuard, but MON's persistent nftables input policy admitted Grafana only from management and the administrative tunnel. Added the existing Wi-Fi and Home WireGuard source networks to the TCP 3000 allow rule. No WAN listener, anonymous access, new tunnel or permission to other monitoring ports was added. Appliance policy, routing and service authentication were unchanged.

Owner: `/etc/nftables.d/daemon-monitor-access.nft`, loaded by `daemon-monitor-access.service`. An internal root-only checkpoint retains the prior file. Validate the entire replacement transaction with `nft -c -f` before applying it; replace only the named table atomically, preserve unrelated tables, and persist the validated configuration. Never flush the whole ruleset. Use locally verified source networks; real tunnel addresses are intentionally excluded here.

## Verification and limits

- Grafana login returned HTTP 200 using the appliance's Wi-Fi, Home WireGuard and administrative WireGuard source addresses.
- A separate controller request passed normal certificate and hostname verification and returned HTTP 200.
- Appliance source-path probes disabled certificate verification; they establish source-policy reachability only. They do not establish phone certificate trust or the complete forwarded client path.
- Existing restrictions on Prometheus, Alertmanager and exporter ports were preserved; no service restart was required.
- End-user mobile confirmation remains pending. Do not represent this as a successful phone login.

Rollback: restore the local checkpoint's persistent policy and validate/apply a named-table replacement transaction. Verify management HTTPS and unrelated monitoring controls after rollback. Restoring the former policy will again exclude the newly allowed mobile paths.
