# Real clean-build browser verification

[browser_acceptance.py](browser_acceptance.py) renders the actual installed NIC-free guest's Phoenix pages over its guest-agent HTTPS relay. It fetches no fixtures, replacement diagram or production data. The browser sends only GETs and sign-in POSTs. Operational POSTs are denied at the relay; the installed API also remains read-only.

The exact captured run nonce, source commit, archive hash, VMID 9911 and deadline must match the live host lease on every relay request. Native Proxmox configuration must show the owned description, no network interfaces and disabled automatic boot. The independent cleanup timer must be active. Native configuration is used because Proxmox's raw configuration representation does not expose the description as a normal field line. No guard was relaxed to accommodate that representation.

The guest validates its local test TLS root for every request and refuses redirects. Only the QA proxy binds 127.0.0.1; the browser's temporary local test-TLS exception is restricted by its request allowlist to that proxy. External browser requests are blocked. SSH uses strict known-host verification, an explicitly supplied existing identity and BatchMode. Passwords, cookies and actual response bodies stay in memory/private local input; none are emitted in the receipt. Temporary proxy keys and supplied temporary credential files are removed by their owners.

## Prerequisites and private inputs

The accepted QA workstation used Python 3.13.5, Playwright 1.63.0 and Chromium 153.0.8010.12. It already had the browser/runtime and trusted Proxmox SSH access. This capability installs no software. Use an approved QA workstation with those compatible prerequisites; binary acquisition/signature and SSH/key enrollment remain separate bootstrap inputs. The guest itself remains the2 vCPU / 3 GiB / 16 GiB Debian 13 fixture defined in the factory.

Create a protected profile from [browser-profile.example.json](browser-profile.example.json), supplying local approved paths and the management SSH hostname. Its profile, exact lease snapshot and credential file must be regular owner-readable 0600 files. The credential schema matches the factory's separately supplied `{"username":"operator","password":"<SUPPLIED_LOCALLY>"}` input. Supply the secret through the protected local intake. Do not put it in argv, source, Git, reports or chat.

Snapshot the exact lease immediately after creation only after checking its source/archive and returned expiry. Preserve it as a 0600 file. Do not re-read a later run's lease and assume ownership. The password/login credential is supplied separately from Git, even for the private repository.

On the QA workstation, from this acceptance directory:

```sh
python3 -B browser_acceptance.py --profile /protected/browser-profile.json --lease /protected/exact-lease.json --credential-file /protected/acceptance-credential.json --receipt /protected/browser-acceptance.json
```

A nonstandard browser may need the optional local runtime-library/font fields; the example contains explicit placeholders. `--port` defaults to 9446 and always binds loopback. A busy port or unavailable dependency fails; the helper never stops another service or installs a workaround. Existing SSH agent/unlock mechanisms may be supplied by the calling environment without publishing their secrets.

## Acceptance and failure handling

Fourteen workspaces are checked at 1440 px desktop and 390 px mobile: Operations, Overview, Atlas, Services, Systems, Investigations, Security coverage, Records, Updates, Plex, Environment controls, Work queue, Live TV and Availability. Each must show the read-only notice, expected source version and actual content, without JavaScript errors or horizontal overflow. An unconfigured producer remains unavailable; this does not fabricate live providers, enroll agents or prove operational integration of every workspace.

The receipt includes browser/source identity,28view results, number of verified native responses, HTTP server failures and transport failures. A client closing a connection after a verified native response is retained as a separate cancellation with its native HTTP status. It cannot hide an SSH/QGA/TLS failure or HTTP server error. Failed runs cannot claim TLS verified before a native response exists. No raw response body, credential or screenshot is retained.

The dated final run passed all 28 views with 75 verified native responses, zero HTTP server errors, zero relay failures and one canceled client connection. Eight boundary cases reject foreign/expired/extra-scope leases, operation POSTs, malformed/oversized requests and weak or symlinked private input. From repository root:

```sh
python3 -B -m unittest discover -s implementations/phoenix-clean-install/acceptance/offline -p 'test_*.py' -v
```

This tool makes no production change and requires no production rollback. On failure preserve its structured receipt, close the local QA relay and release only the exact owned guest through [cleanup_owned.py](cleanup_owned.py). The existing host expiry guard remains authoritative. Do not open a guest NIC or reset production observation counters to pass a test. The [current acceptance receipt](verification-current-20261105.json) records actual native/API/browser/cleanup results and outstanding whole-environment limits.
