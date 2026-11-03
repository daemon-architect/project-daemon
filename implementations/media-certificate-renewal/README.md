# Downloader certificate delivery

**Verified 3 November 2026 UTC, Phoenix E308.** The certificate job rejected SABnzbd's normal `303` redirect at `/`, although `/login/` returned `200` with trusted TLS. Because the old worker restarted consumers before checking HTTPS and saved state only after success, a failed check could leave a repeated reload path. The deployed repair reconciled the certificate already being served, without restarting either downloader. The native service passed and the independent observer returned zero workflow failures. All 39 functional checks passed. A later ordinary calendar invocation completed successfully without a reload or application restart. [Dated aggregate verification](verification-20261103.json).

## Behavior and dependencies

[certificate_reloader.py](certificate_reloader.py) retains the existing five VPN/privacy prerequisite units, source certificate validity, certificate/private-key pair checks, protected local copy and consumer activation. It now also verifies the source chain against the private CA, checks the exact served leaf with private-CA/name validation and queries SABnzbd's `/login/` route. The qBittorrent API keeps its existing `200`/`403` unauthenticated contract. No unauthenticated endpoint is considered proof of full application functionality; the independent functional monitor checks the applications separately.

Already-loaded certificate bytes and successful current delivery update only a stale protected receipt. HTTP failure or unknown TLS failure does not cause a speculative restart. `--reconcile-loaded` refuses every install/restart path if the current leaf/pair cannot be proven. Stopped clients remain stopped; failed/transitioning clients stop the job for review. A genuine changed-certificate activation still uses the existing guarded restart flow; the receipt is accepted only after delivery passes. An unavailable TLS consumer holds the job for the existing recovery path, rather than guessing that a restart is safe.

Copies use an exclusively created random file, a no-follow directory descriptor and directory-relative replacement. Fixed `.new` symlinks and final symlinks cannot redirect a root write outside the intended directory. The target TLS directory must have the expected owner and no group/world write access. Private-key bytes stay on the downloader and are never returned in status or exported. This protects the copy operation; it does not certify an uncompromised application or host.

[install.py](install.py) accepts only the original reviewed worker or the known intermediate commissioning revision. It checks actual current TLS without writes, retains protected prior source/state/configuration, deploys atomically, and runs the real native service with a temporary enforced no-restart argument. It removes that temporary override afterward and restores the timer's original active state. The existing relative timer fragment remains historical base input; the required [calendar override](units/daemon-media-download-cert-reload.timer.d/95-certificate-calendar.conf) clears relative settings and observes persistent quarter-hour deadlines with small jitter. It must not be omitted during rebuilding.

## Build inputs

Target: the existing Rocky Linux 10.2 x86_64 downloader, native Python 3.12 (standard-library code requires Python 3.11+), systemd, OpenSSL and curl. [SOURCE-MANIFEST.json](SOURCE-MANIFEST.json) pins the actual source and installer candidate.

Required existing inputs and order:

1. Reconstruct private DNS, pinned management routing and PKI delivery. The source certificate, key and root trust file remain `/etc/daemon/media-web/tls.crt`, `tls.key` and `root-ca.crt`. Supply real protected key material separately; nothing in this component generates a replacement CA or bypasses validation.
2. Reconstruct the existing `sabnzbd` service account, `/var/lib/sabnzbd/tls`, qBittorrent/SABnzbd units and existing privacy-policy/guard units. The job never starts an operator-stopped client. The source lists the exact five required units; missing or inactive prerequisites hold activation.
3. Provision [config.example.json](config.example.json) locally with the current certificate DNS name and the same pinned private address used by the previous worker. The actual site values are excluded. The worker rejects public destinations, unknown fields and unsafe configuration ownership/mode.
4. Install the current worker and actual units below. Follow [the broader service/recovery dependencies](../../docs/IMPLEMENTATION.md) for systems that this upgrade does not build. Remaining whole-environment reconstruction is not implied by these commands.

## Existing-owner upgrade

Copy this complete reviewed component to the downloader through established authenticated management access. Protect the separate filled site JSON as root-owned mode 0600. From this directory:

```sh
sudo python3 -B install.py --check --config-input /absolute/private/cert-site.json
sudo python3 -B install.py --config-input /absolute/private/cert-site.json
```

`--check` verifies eligibility/current delivery and changes nothing. During the incident repair, `--resume-paused` additionally restored the active state captured in its specific protected pause receipt. Do not use that option for an unrelated later maintenance hold. An already-installed worker accepts `--check`; the installer refuses to overwrite an unknown successor or silently repeat an installation.

Expected native worker SHA-256: `61e82bb9428be498098cf51baff0c848df7ffc78591aea9f71e97c606b79558f`. The actual repair preserved both downloader process identities. The default already-loaded branch also passed with install/restart callbacks explicitly blocked. No actual certificate change or live fresh-host reconstruction was forced for this acceptance.

## Fresh component placement

These are reconstruction inputs, not a commissioned whole-host installer. After the prerequisites above and private configuration are in place, run from this component on the target:

```sh
sudo install -m 0700 certificate_reloader.py /usr/local/sbin/daemon-media-download-cert-reload
sudo install -m 0600 /absolute/private/cert-site.json /etc/daemon/media-cert-reload.json
sudo install -m 0644 units/daemon-media-download-cert-reload.service /etc/systemd/system/
sudo install -m 0644 units/daemon-media-download-cert-reload.timer /etc/systemd/system/
sudo install -d -m 0755 /etc/systemd/system/daemon-media-download-cert-reload.timer.d
sudo install -m 0644 units/daemon-media-download-cert-reload.timer.d/95-certificate-calendar.conf /etc/systemd/system/daemon-media-download-cert-reload.timer.d/
sudo systemctl daemon-reload
sudo /usr/bin/python3 /usr/local/sbin/daemon-media-download-cert-reload --reconcile-loaded
sudo systemctl enable --now daemon-media-download-cert-reload.timer
```

The explicit reconciliation command requires the certificate already to be served. If initial delivery genuinely needs activation, use the default native service only during reviewed commissioning/maintenance: `sudo systemctl start daemon-media-download-cert-reload.service`. That path can restart active downloader clients for a real certificate change. Stop for source mismatch, wrong pair/CA/name, unexpected service state, unsafe destination, failed guard, unexpected HTTP response or unproven delivery. Do not weaken the tests or reset loaded-state files to force success.

## Operations, notifications and rollback

```sh
systemctl show daemon-media-download-cert-reload.service -p Result -p ExecMainStatus
systemctl show daemon-media-download-cert-reload.timer -p ActiveState -p NextElapseUSecRealtime
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

Phoenix's existing workflow observer and independent functional checks continue without a browser. The actual desktop/mobile Security Coverage view displayed passed workflow checks while retaining the original security reviews. Read current workflow evidence and Records E308; a successful receipt concerns that dated certificate delivery, not every PKI system. The original AIDE review findings remain and are not reset by this repair.

The installer keeps checkpoints under `/var/lib/daemon/certificate-config-provenance-20261103/before-*`. On a failed upgrade, leave the timer paused, preserve the native failure and inspect source/config/receipt and current TLS. It removes only its own temporary no-restart override; failure does not silently resume the timer. To roll back source/configuration, compare current hashes with the checkpoint, restore only owned changed files atomically and reload systemd. Preserve a deliberate installation hold. Restoring the old worker reintroduces the redirect bug, so do not resume it blindly. No package downgrade, VM restore or application restart is part of the accepted rollback evidence.

## Trust and credential evidence

Metadata checks covered six application credential files. Five used owner-only mode 0600; Seerr used 0640 inside a private 0700 directory with no other nonroot service-group members and no extended file ACL. Values were not exported, and no password/authentication setting changed. These are bounded file-access checks, not a complete identity audit.

Installed `ca-certificates` and `p11-kit-trust` verification passed. Each guest still has 35 old PEM and 140 old alias paths requiring retirement provenance. The [read-only diagnostic](trust_retirement.py) matches only explicitly selected historical public-certificate SHA-512 records against a native full-certificate distrust export. Here the safe export contained no complete distrusted certificates, so it correctly remained `review_required`. Missing roots were not restored; absence alone does not prove authorization. Historical symlink targets are outside this baseline's captured evidence.

During exploratory collection, a device-path export replaced the standard stdout link. It was restored on all three guests after matching the replacement certificate set to current public roots; peer links and 39 functional checks passed. Unsafe scripts were retired. The published helper writes only a new public-certificate file inside a private temporary directory and never uses `--overwrite`. Tests reject shared/symlink scratch and existing destinations. Native exporters may replace paths atomically; use an isolated file, rather than an output-device pathname. [p11-kit's extraction contract](https://p11-glue.github.io/p11-glue/p11-kit/manual/trust.html) also documents that issuer/serial-only distrust entries are not representable in these certificate exports.

The diagnostic can be repeated locally, without changing trust:

```sh
sudo python3 -B trust_retirement.py
```

No diagnostic here accepts an integrity baseline, explains every site configuration, proves malware absence or completes sustained unattended/isolated whole-environment acceptance.
