# Dynamic Proton monitoring and truthful connection colors

Implemented and verified 2026-10-17.

Cerberus Monit now runs `Proton_VPN` every minute using the current wg4 observation. The check has no fixed provider endpoint. It requires fresh observation data, an enabled interface, a recent handshake, a successful tunnel probe and the observer's reachable result. Provider server hints are shown only when they match a restrictive format; keys and addresses never appear in the check output. Missing/stale evidence produces a nonzero result. Latency-only warnings remain visible in the output without classifying a verified tunnel as disconnected.

The custom check lives in the existing Monit include directory and does not edit vendor files. It registers an alert after two failing cycles. Notification delivery depends on the separately configured Monit alert destinations; external delivery was not tested. The check does not restart services, change routing or switch profiles. Normal future profile changes are followed automatically on the next poll.

Phoenix now separates connection state from performance. A fresh, verified connected route renders all seven path nodes/links green. Latency is highlighted in its own metric and supporting text. Failed tunnel evidence still renders red; stale evidence renders yellow. No connectivity requirement was removed to change the colors.

Validation: seven checker tests passed; native Monit syntax validation passed; direct execution returned success; Monit's scheduled execution reported OK and Monitored. An authenticated browser check verified seven green path elements, a separate latency warning and zero JavaScript errors. Rendering checks also verified red for failed evidence and yellow for stale evidence. No tunnel change was performed during these checks.

Files: `check.py` is the sanitized deployed checker, `test_check.py` its regression suite, `proton.conf` the Monit include, and `phoenix-path.patch` the exact UI change. The checker requires the existing protected Cerberus observer at its documented local path. Provider profiles, credentials, WAN/VPN addresses and deployment transports are excluded. Rollback removes only the added Monit include and checker after validating the remaining Monit configuration; the UI checkpoint can restore its three changed web assets. Do not restore unrelated firewall configuration.
