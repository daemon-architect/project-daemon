# Postboot recovery repairs

The Enterprise guests and local applications returned, but background recovery jobs still failed. These repairs preserve the original guest allowlist, privacy restrictions, identities, schedules and stopped services.

| Capability | Actual source | Decision and verification |
|---|---|---|
| Boot recovery | [worker](../enterprise_boot_recovery.py), [native-flow tests](../test_enterprise_boot_recovery.py), [empty-history tests](../test_empty_stop_history.py) | An empty `journalctl --grep` result exits 1. Accept it only when stdout/stderr are empty and a separate current-boot journal read produces one valid record. Permission errors, malformed/unavailable/truncated journals still hold startup. Live run checked 11 guests, started zero, and retained its minute timer. |
| Certificate consumers | [complete template](daemon-media-download-cert-reload.py.in), [selection policy](../consumer_policy.py), [tests](../test_consumer_policy.py) | Renew only currently active consumers. Failed or transitioning consumers remain failures. Recheck before restarting; never start an inactive client. Local HTTPS retains CA verification. The initial native certificate job passed with SAB active and torrent inactive; after recovery both clients are active under their existing guards. |
| Torrent port renewal | [complete template](daemon-proton-port-renew.py.in), [gate policy](../port_gate_policy.py), [tests](../test_port_gate_policy.py) | A root-owned regular native gate, no group/world writes, at most 60 seconds old, must explicitly deny the inactive torrent unit. Close inbound ports, write `blocked`, request no mapping. A permitted-but-inactive, failed, stale or unknown state still fails. The initial native job passed as blocked; normal renewal became healthy after Proton recovered. A blocked result is not reported as healthy privacy. |
| Watchlist error evidence | [complete worker](watchlist_reconcile.py), [categorizer](../safe_failure_category.py), [tests](../test_safe_failure_category.py) | Classify the existing exception without its URL/message/token. Preserve two checks, three-minute cancellation gate, completed-media protection and no file deletion. No additional request or job launch was performed. The first scheduled result recorded an OS network error. After the VPN recovered, the existing schedule synchronized successfully; no extra cloud diagnostic was run. |

## Target and prerequisites

Boot repair targets the existing Proxmox Forge host, root, Python 3, journal access, existing approved `/etc/daemon/enterprise-boot-recovery.json`, matching storage guards and installed native service/timer. Downloader templates target the installed Enterprise Linux 10 guest, Python 3, OpenSSL, curl, firewalld/nftables, the existing guarded VPN/client units, SAB account, trusted TLS files and protected local qBittorrent credential schema (`username`, `password`). Watchlist targets the existing Seerr account and SQLite database/settings, its local Radarr/Sonarr/download APIs and root trust. Credentials, certificates/private keys, native policy and media databases are not supplied by this component.

These are exact reconstruction inputs for these helpers, with explicit external application/native-unit prerequisites. They are not a fresh build of the entire media stack or environment. The downloader templates were manually reviewed in full and compared byte-for-byte with deployed source after substituting their explicit site placeholders. Only match booleans/digests returned from that comparison; unreviewed deployed source was not exported.

## Offline checks and rendering

From the parent directory:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'
python3 -B -m unittest discover -s postboot-repairs -p 'test_*.py'
```

On the downloader, copy `site.example.json` to `/root/protected-provision/media-recovery-site.json`, fill its DNS/address placeholders locally, keep it root-owned mode 0600, then render without changing services:

```sh
python3 postboot-repairs/render_templates.py \
  --settings /root/protected-provision/media-recovery-site.json \
  --output /root/protected-provision/rendered-media-recovery
```

Rendering rejects invalid DNS, non-IPv4 addresses, unresolved placeholders, unsafe settings ownership/permissions and existing output directories. It prints no values. Supply actual VPN values separately; do not commit rendered files.

## Existing installation deployment

Before replacing a helper, compare its SHA-256 with the reviewed transition record, verify the current unit/provider dependencies and save its bytes and native unit states in a root-only checkpoint. Stop only that helper's timer/path and wait for its current invocation to finish. Install the reviewed worker with root ownership and mode 0755. Preserve the existing service/timer/path bytes and their enabled/active state. Do not install the example watchlist/native boot units over a different deployed hardening profile.

Forge worker replacement and acceptance:

```sh
sha256sum /usr/local/sbin/daemon-media-boot-recovery
install -o root -g root -m 0755 enterprise_boot_recovery.py /usr/local/sbin/daemon-media-boot-recovery
systemctl start daemon-media-boot-recovery.service
systemctl show daemon-media-boot-recovery.service -p Result -p ExecMainStatus
```

Only run that acceptance when the policy, storage guards and intended power states are verified; its normal purpose includes starting approved stopped guests. This deployment verified all eleven were already running. An independent test suite exercises actual native-flow branches with command mocks.

Downloader replacements, from the protected rendered directory:

```sh
install -o root -g root -m 0755 daemon-media-download-cert-reload.py /usr/local/sbin/daemon-media-download-cert-reload
install -o root -g root -m 0755 daemon-proton-port-renew.py /usr/local/sbin/daemon-proton-port-renew
systemctl start daemon-media-download-cert-reload.service
systemctl start daemon-proton-port-renew.service
systemctl show daemon-media-download-cert-reload.service daemon-proton-port-renew.service -p Result -p ExecMainStatus
```

Those commands may reload active certificate consumers, but must preserve an inactive torrent client. Port renewal may legitimately report `blocked`; that is an enforced dependency hold, not proof the VPN is healthy. Existing outbound kill switches remain independent.

For watchlist instrumentation, install `watchlist_reconcile.py` as `/usr/local/sbin/daemon-watchlist-reconcile`, root mode 0755. Preserve its existing unit and timer; let its natural schedule run. Do not manually launch external diagnostics where the operator declined them. The supplied unit/timer are the established dependency/hardening schema, not evidence a fresh install was tested.

## Failure, rollback and acceptance

Stop on changed source, missing policy, unsafe trust/ownership, journal failure, mismatched TLS key, changed VPN guard, failed/transitioning consumer or unexpected mount. Do not start stopped consumers, weaken egress, change management routing or erase original integrity findings. A certificate reload can briefly interrupt an active consumer; it does not reboot the VM.

Rollback restores the exact checkpointed helper bytes/owner/mode while its own trigger is paused, restores the captured trigger state, and runs the same applicable native checks. Preserve failure receipts; do not reset the AIDE baseline. The combined helper rollback was not live exercised.

Live source hashes and dated aggregate outcomes are in [verification](../verification.json) and [template comparison](template-comparison.json). The first strict reboot acceptance failed; the [verification-only follow-up](../verification-followup.json) passed and preserves the earlier failure. A NIC-free clean reconstruction of these new repairs and the whole environment remains unverified.
