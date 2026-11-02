# Media suite web access

[Implementation index](../../docs/IMPLEMENTATION.md) · [Functional checks](../monitoring/functional-assurance/README.md) · [Configured controller provider](../phoenix-clean-install/providers/functional/README.md)

## Failure and operator outcome

An old Seerr worker was registered at `/sw.js` with origin-wide scope. It could intercept navigation to Prowlarr, Radarr and Sonarr and show Seerr's cached “You are offline” document when a fetch failed. A previous navigation-preload compatibility patch did not fix the shared scope. Seerr's compiled client also registered that root worker through its `/requests/` proxy. A backend HTTP-200 result could therefore coexist with a misleading offline page on a phone.

The deployed proxy now retires only that root registration, serves Seerr's worker at `/requests/sw.js`, rewrites the served registration URL and isolates its offline cache/URL. A dark, static `/media-recovery` page updates/unregisters only the old root worker and returns to Prowlarr. It does not erase browser data, cookies, logins or caches. Applications, credentials, firewall/DNS/VPN policy and original integrity baselines are unchanged. Nginx was gracefully reloaded; Plex and the applications were not restarted.

**Server acceptance is distinct from device acceptance.** All six real suite APIs, trusted HTTPS web documents and 38 linked same-origin assets passed. A later natural controller cycle first passed 38 functional checks. Dependency validation then found that the working Plex certificate name also needed an explicit DNS-monitor identity; the helper adds that check on the existing configured Plex address, for 39 total, without a resolver or network change. A later natural 39-check cycle, healthy independent guardian and actual 21-check Access group on desktop/mobile then passed. The affected phone has not supplied a successful end-to-end result; count-only observation saw no suite TCP traffic during its short WG1 sample. Its exact failure is unresolved. A diagnostic browser relay was denied by existing forwarding policy and removed; that failed diagnostic is not a service failure. No device screenshot or successful production mobile rendering is claimed.

## Inputs and dependencies

| Input | Purpose |
| --- | --- |
| [install.py](install.py) | Digest-guarded existing Nginx proxy overlay, checkpoint, syntax check, graceful reload and guarded failure rollback |
| [nginx-navigation.conf](nginx-navigation.conf) | Exact static routes, no-store worker and restrictive recovery-page policy |
| [retire-root-sw.js](retire-root-sw.js) | Retire only the legacy root registration; no fetch interception |
| [recover.js](recover.js), [HTML](recovery.html), [CSS](recover.css) | Same-origin recovery without clearing browser state |
| [navigation_health.py](navigation_health.py) | Credential-free, bounded local trusted-HTTPS scope/asset verification |
| [service](daemon-media-navigation-health.service), [timer](daemon-media-navigation-health.timer) | Dedicated non-login identity, loopback-only egress, five-minute checks and boot recovery |
| [health configuration](health-config.example.json) | Explicit hostname placeholder plus exact reviewed owned-asset digests |
| [register_guard.py](register_guard.py) | Add only this timer to the exact media target in the existing controller registry |
| [verification](verification.json) | Dated native HTTP/API/asset, natural-cycle and isolated browser evidence, including limits |

This is an **existing-install overlay**, not a complete clean build of the media hosts. Required local inputs: reviewed current proxy and digest, working `/requests/` Seerr proxy with the supported `$app`/`sub_filter` layout, current private PKI trust and name resolution, active applications, root access and the existing controller registry. Tested runtime: Python 3.12.15 and Nginx 1.26.3 on Media Ops; the controller uses its existing functional-provider runtime. App versions are recorded in the receipt. Unknown proxy structure or concurrent source drift stops writes.

Upstream dependencies are DNS, private certificate trust, the actual service routes and the application's served script inventory. Downstream consumers are browser worker registrations, Seerr's scoped cache, the guard's state and native timer, the controller target registry, functional-health API, Phoenix Operate/Records and the existing independent guardian. The guard does not restart an application, delete client data, reset integrity baselines or silently edit new upstream source.

## Existing Media Ops deployment

Review the existing configuration locally; never publish it. Run from this directory on the media host after reviewing all five assets and confirming the applications are active:

```sh
sudo nginx -t
sudo systemctl is-active nginx seerr prowlarr radarr sonarr
sudo sha256sum /etc/nginx/nginx.conf
sudo python3 -B install.py --expected-current-sha256 '<REVIEWED_CURRENT_NGINX_SHA256>'
sudo nginx -t
```

The installer requires the exact reviewed path layout and absence of its new namespace. It preserves all other config bytes and saves a root-only checkpoint under `/var/backups/daemon/media-navigation-*`. It refuses a second deployment; review an upgrade explicitly instead of repeatedly installing over live state. The canonical recovery document has **no trailing slash**; the slash form redirects to it. The initial slash/static-alias error was caught and corrected before final HTTP acceptance.

Replace only `hostname` in a local copy of `health-config.example.json` with the actual certificate/DNS name. Keep the asset hashes unchanged unless reviewing and deploying matching new assets. The health account must not already belong to another workload; the paths below must be unused. `/etc/daemon` must already exist.

```sh
sudo useradd --system --user-group --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin media-navcheck
sudo install -o root -g root -m 0755 navigation_health.py /usr/local/sbin/daemon-media-navigation-health
sudo install -o root -g root -m 0644 /root/protected-provision/media-navigation-health.json /etc/daemon/media-navigation-health.json
sudo install -o root -g root -m 0644 daemon-media-navigation-health.service daemon-media-navigation-health.timer /etc/systemd/system/
sudo systemd-analyze verify daemon-media-navigation-health.service daemon-media-navigation-health.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-media-navigation-health.service
sudo systemctl enable --now daemon-media-navigation-health.timer
sudo systemctl show daemon-media-navigation-health.service -p Result -p ExecMainStatus
sudo systemctl list-timers --all daemon-media-navigation-health.timer
```

The guard stores only derived checks in `/var/lib/media-navigation-health/current.json` (0640, dedicated account). Its account, empty capabilities, protected filesystem and IPAddressDeny/loopback allow policy are in the supplied unit. The request keeps hostname/SNI and system trust validation while the connection is explicitly loopback. It checks four owned assets, Seerr's scoped worker and the actual served registration script. A changed script inventory triggers bounded rediscovery; unknown/missing registration fails. Update detection does not prove compatibility with an untested future app release.

On CTRL, verify the expected target is present and keep the protected registry private:

```sh
sudo sha256sum /etc/daemon/autonomy-targets.json
sudo python3 -B register_guard.py --expected-current-sha256 '<REVIEWED_CURRENT_REGISTRY_SHA256>'
```

An exact repeat is a no-op. Only the new timer requirement is added; all other targets, identities, services, exceptions and timers are retained. This explicit registration prevents disabling the timer from silently removing it from supervision.

## Controller web checks

The existing three-minute functional worker now requires the expected actual login document for each suite app. It validates HTTPS identity/trust, HTTP 200, content markers, forbidden offline text and bounded response size. Seerr has an explicit 512 KiB allowance; the other documents retain 64 KiB. The hard maximum is 1 MiB. No raw body, URL query or credentials enter results. API readiness remains a separate check.

Prepare a root-only local copy of [the six-page template](../monitoring/functional-assurance/media-web-contracts.example.json), replacing all example hostnames. Every HTTPS name must also be in the configured DNS map and validated native peer set. The provider's full [39-check template](../phoenix-clean-install/providers/functional/configuration.example.json), [policy](../phoenix-clean-install/providers/functional/policy.py) and [current exact-cohort verifier](../phoenix-clean-install/providers/functional/verify_live.py) match the new schema. The dated original 32-check acceptance is preserved.

On the existing controller, review the worker diff and source digest before these steps. Save the current worker to a unique root-only checkpoint, retaining its original owner/mode. Do not overwrite an existing checkpoint. Then, from the functional-assurance directory:

```sh
sudo sha256sum /usr/local/sbin/daemon-functional-assurance
sudo install -d -o root -g root -m 0700 /root/protected-provision/media-web-worker-checkpoint
sudo cp --no-clobber --preserve=all /usr/local/sbin/daemon-functional-assurance /root/protected-provision/media-web-worker-checkpoint/daemon-functional-assurance
sudo chmod 0600 /root/protected-provision/media-web-worker-checkpoint/daemon-functional-assurance
sudo install -o root -g root -m 0755 functional_assurance.py /usr/local/sbin/daemon-functional-assurance
sudo sha256sum /etc/daemon/functional-assurance.json
sudo python3 -B apply_web_contracts.py --contracts /root/protected-provision/media-web-contracts.json --expected-current-sha256 '<REVIEWED_CURRENT_CONFIG_SHA256>'
systemctl list-timers --all daemon-functional-assurance.timer
```

The helper preserves all unrelated contracts and protected references. It also adds only the missing canonical Plex DNS-monitor identity, reusing the existing Plex address; a conflicting alias or missing baseline stops writes. No DNS server is modified. It uses an atomic update and root-only config checkpoint and refuses concurrent source drift. Source installation must be separately digest-guarded and checkpointed as above; the helper does not install code, revise the native peer policy or prove those prerequisites. No application restart or cadence change is required. Wait for a later natural observation; require the exact configured IDs, 39 checks passing, current source hashes and the independent guardian. Actual Phoenix Operate desktop/mobile showed all six named web contracts in its DNS/HTTPS Access group, with no overflow or JavaScript errors. Future acceptance must verify the same deployed result. A passing controller check does not prove a user's route, certificate trust or account login.

## Tests, stop conditions and rollback

```sh
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

The navigation tests cover exact config insertions, unknown/duplicate layout rejection, worker and cache regressions, bounded script discovery, registry preservation and idempotence. Functional tests cover expected/wrong/offline/oversize pages, bounded marker schema, absence of raw-body disclosure and exact six-contract preservation. The optional [browser lifecycle check](verify_browser_lifecycle.py) uses included reviewed historical workers and fixture HTML on loopback; it is not a production login test. Run it with an already available Playwright installation and Chromium (`PLAYWRIGHT_CHROMIUM_EXECUTABLE` may specify the executable). No browser installation is part of this repair. Both contexts and the fixture listener close after the test.

Stop on a changed proxy/source digest, unsafe file ownership, inactive app, failed syntax/trust check, incorrect route, unrecognized compiled registration, failed timer, stale observation or mismatched native policy. Do not clear findings or relax TLS/firewall policy to make a check green.

Rollback is guarded and dependency-aware: verify the deployed Nginx digest against the receipt, restore only its matching protected original config with original owner/mode, syntax-check and gracefully reload. Remove the new static include/assets only after proving no current config references them and their hashes still match. Before removing the native guard, remove only its exact timer requirement from the protected controller target; preserve other concurrent registry changes. Stop/disable only that guard timer, wait for a finished guard service, remove only matching owned guard paths and reload systemd. Do not restore an old full registry over unrelated changes. Never remove the existing media accounts or original integrity database.

For the web monitor, verify the live worker/config digests, restore their matching protected checkpoints atomically with original permissions, keep the existing functional timer and wait for a later natural result. Restore the matching policy/template only if it actually changed. Preserve dated failed and successful receipts. No live rollback exercise or complete fresh-host reconstruction is claimed.
