# Guarded Proton activation and Wi-Fi website exceptions

System context: [cerberus](../../docs/infrastructure/cerberus.md) · [media](../../docs/infrastructure/media.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

Implemented on 2026-10-17. This supplements the earlier staging-only implementation; historical staging receipts remain historical.

## Operator workflow

Phoenix’s Proton locations page now offers Activate for saved configurations. A confirmation explains that media acquisition is held during switching and general Internet may temporarily use the existing ISP fallback. The original live profile was saved into restricted storage as a selectable return profile, so it does not need to be downloaded again. Saving a profile alone still does not activate it.

The authenticated API accepts only a saved profile identifier. It queues a root-owned execution workflow instead of exposing provider keys to the browser. A separate, source-restricted SSH key can invoke only the constrained activation receiver on Cerberus; it cannot open a shell. The receiver pins the existing wg4 server and peer and rejects a different tunnel address or an unexpected peer layout. Existing interface addresses, routes, DNS, firewall policy and other WireGuard tunnels are retained.

Before changing wg4, the controller publishes a media hold and requires acknowledgements from the existing acquisition safety gates. Supervisor updates are serialized to prevent stale permissive heartbeats racing the hold. The receiver saves the previous keys, endpoint and runtime configuration locally, arms a separate timed rollback process, changes only the pinned profile fields, and applies an interface-specific WireGuard sync. It checks the selected peer’s recent handshake, the existing tunnel probe and protected configuration. Failed checks restore the prior wg4 settings. A startup recovery hook handles pending transactions. Ambiguous transport failures leave acquisition held for review. Requests are not automatically replayed after a worker crash. Sanitized action receipts are bounded to 200 records.

## Verification and limits

- Seventeen local tests passed across profile intake, metadata/location handling, activation API boundaries, protected-configuration comparison and mocked rollback.
- The deployed saved profile passed read-only receiver preflight. The separately saved original profile also passed preflight.
- Authenticated browser checks verified the enabled control, existing profiles, desktop/mobile layout, and simulated confirmation/queue feedback with no JavaScript errors.
- The initial browser tests submitted no live activation. A subsequent user-selected profile switch was completed and verified after correcting two false-negative checks. Guard-triggered rollback to the original profile was observed, then successful activation produced a fresh handshake, passing tunnel probe, unchanged protected configuration, and both media gates permitted. Timed watchdog and reboot recovery remain untested.
- A saved profile’s provider location is metadata, not independently established provider ownership.

## Wi-Fi-only website exception

A logged IPv4 TCP/UDP HTTPS rule sends the approved retail hostnames through the existing ISP gateway before the Wi-Fi Proton rule. It does not apply to the home or management WireGuard interfaces or acquisition hosts. Initial hostname-alias snapshots missed rotating DNS answers. A native scheduled job now refreshes the exact two hostnames every minute, keeps recently observed public IPv4 answers for at most one hour, and caps the table at 256 entries. Private addresses are rejected. DNS failure adds no new addresses; expired addresses are removed. The native scheduled entry and a fresh automatic status timestamp were verified. One existing Wi-Fi destination connection was reset to allow the changed route to take effect; no global state flush occurred.

This remains an IP-based exception: shared CDN addresses can cover other sites, alternate browser DNS may return different answers, and a website may independently deny the ISP address. It does not guarantee browser access. The user confirmed successful browser access on 2026-10-17. Traffic inside a device’s WireGuard tunnel does not enter on the Wi-Fi interface and cannot match this Wi-Fi-only rule.

## Source and recovery

The adjacent source snapshots are sanitized implementation references, not a turnkey installer. Deployment identifiers and management connection details use explicit placeholders. Receiver and worker paths describe the deployed structure; fill placeholders only inside the protected environment. Required dependencies include the existing Phoenix authentication and mutation guard, root-only profile store, media safety supervisor, pinned SSH trust, OPNsense WireGuard models, Python DNS resolver, and the existing tunnel observer. Deployment scripts, credentials, provider profiles and SSH private keys are excluded.

Disable the website rule and native DNS refresh job, apply, then remove its unused alias to roll back the exception. For activation, disable the request path and UI readiness marker first; retain pending recovery state until the tunnel is verified and acquisition can safely resume. Never restore an old full firewall configuration over subsequent unrelated changes.

## Range tester interface clarification

Read-only inspection confirmed an enabled Range/Sandbox tester assignment on wg3 and an existing native dynamic menu entry. Its absence from the static menu cache was normal; dynamic entries are generated separately. Browser visibility and a remote tester’s connectivity were not verified. No Range policy changed as part of this work.


## Live activation follow-up

The initial switch rolled back after the new peer handshake and tunnel probe had already passed. The final other-tunnel check compared complete runtime strings; this was too strict for peer ordering and learned roaming endpoints. It now compares normalized interface/key/allowed-network invariants while ignoring learned peer endpoints. Exact configured protection remains separately checked. A regression test verifies that ordering and roaming do not fail the guard, while key and allowed-network changes still do. Failure receipts identify the failed stage without exposing keys or addresses.

The selected endpoint then activated successfully. Its higher latency produced a gateway `delay` warning with zero packet loss, which the observer incorrectly treated as an outage before attempting its tunnel probe. The observer now accepts `none` or `delay` only when the existing tunnel-bound probe succeeds and the handshake is fresh. Loss, down, unavailable or failed-probe conditions remain non-permissive. Gateway thresholds and firewall failover policy were not relaxed. Both media gates subsequently returned permitted. Higher latency remains a performance characteristic of the selected location.


Follow-up: [Dynamic Monit monitoring and connection colors](../proton-monitoring/README.md).


[Profile switch feedback](SWITCH-FEEDBACK.md) documents current operator indicators.


[Safe upload validation](UPLOAD-VALIDATION.md) documents rejection diagnostics.


[Dual-stack intake](DUAL-STACK-INTAKE.md) documents IPv4 selection and limits.


[Recovery validation](RECOVERY-VALIDATION.md) distinguishes isolated tests from live failure acceptance.
