# Wazuh repository metadata recovery

Wazuh's native `dnf-makecache.service` failed because selected HTTP mirrors reset the connection while downloading repository metadata. The vendor's mirror-list endpoint already used HTTPS; that alone did not ensure HTTPS for the actual mirror downloads.

This component selects HTTPS-only mirrors for the enabled Rocky BaseOS, AppStream and Extras repositories, then bounds the native cache job. It neither installs packages nor changes Wazuh, DNS, routing, credentials or the native timer schedule. It does not claim that a cache refresh proves patch installation or malware absence.

## Inputs and authority

Accepted target: existing Rocky Linux 9, x86-64, DNF 4, systemd and Python 3, with vendor `rocky.repo`, `rocky-extras.repo` and `dnf-makecache.service` already installed. Use root on the Wazuh host through its established management path. This is a reconstruction input for the metadata-maintenance component, not a complete Wazuh installation.

No secret environment variables are needed. The official `mirrors.rockylinux.org` HTTPS selector is the sole source this helper can alter. Repositories outside its three allowlisted IDs remain unchanged. Signature verification must already be enabled. Unknown selectors, credential-bearing URLs, writable or symlinked files, duplicate configuration and unknown existing implementations stop installation.

| File | Placement / purpose |
| --- | --- |
| `repository_policy.py` | `/usr/local/lib/daemon/repository_policy.py`; preserves vendor configuration/comments and requests `protocol=https` for enabled Rocky mirrors |
| `cache-bounds.conf` | `/etc/systemd/system/dnf-makecache.service.d/daemon-cache-bounds.conf`; finite native job and retry policy |
| `install.py` | Verification by default; `--apply` installs only known/missing sources, checkpoints repositories and restores them if unit validation fails |
| `test_repository_policy.py` | Tests source scope, GPG preservation, URL/credential rejection, disabled repositories, idempotence and native bounds |
| `verification.json` | Dated aggregate native evidence, with raw logs and site configuration retained inside the lab |

## Deploy and verify

From the repository root, first run the tests:

```bash
python3 -B -m unittest discover -s implementations/monitoring/wazuh-metadata-cache -p 'test_*.py' -v
cd implementations/monitoring/wazuh-metadata-cache
sudo python3 install.py --apply
sudo python3 install.py
sudo systemctl start dnf-makecache.service
sudo systemctl show dnf-makecache.service -p Result -p ExecMainStatus -p TimeoutStartUSec -p RestartUSec -p StartLimitBurst
sudo systemctl is-active dnf-makecache.timer
sudo systemctl is-active wazuh-manager.service wazuh-indexer.service wazuh-dashboard.service
```

The existing native timer remains the owner. Each attempt has a six-minute wall-time deadline, three DNF transfer retries, a 30-second transfer timeout and minimum rate of 10 KiB/s. A failed service retries after two minutes, with at most three service starts in thirty minutes. The original error remains in the journal. A successful execution, rather than `reset-failed`, resolves the failed state. Exhausting retries remains visible to the existing automation observer; there is no success marker written around a failed command.

`makecache --timer` may legitimately skip fresh metadata. To require a real new download for an acceptance test, use an explicitly owned, detached one-shot:

```bash
sudo systemd-run --wait --unit=daemon-metadata-acceptance --property=Type=oneshot --property=TimeoutStartSec=360 --property=UMask=0077 /usr/bin/dnf --setopt=retries=3 --setopt=timeout=30 --setopt=minrate=10240 --setopt=skip_if_unavailable=False --refresh makecache
sudo systemctl show daemon-metadata-acceptance.service -p Result -p ExecMainStatus
```

Wait for the one-shot to finish before starting a second cache job. Native DNF locking is retained. Keep raw journal output local; do not export repository credentials or unrelated configuration. A successful forced download plus the normal service result, active timer, unchanged Wazuh repository/global DNF defaults and healthy Wazuh services are the acceptance checks.

## Failure and rollback

Stop on an unknown source, upstream selector rejection, invalid signature, low storage, active package transaction, unknown file contents or unavailable Wazuh dependencies. Do not disable GPG/TLS checks, erase caches, mark unavailable repositories as optional, change the gateway, or install packages merely to obtain a green cache status.

The installer prints a protected `/var/backups/daemon/wazuh-metadata-<STAMP>` checkpoint. Select that exact reviewed checkpoint locally. Before rollback, wait for any active package transaction; only stop this metadata job, never an installer or updater. Confirm the two deployed file hashes match the accompanying evidence before removing them. Then:

```bash
metadata_checkpoint='/var/backups/daemon/wazuh-metadata-<REVIEWED_STAMP>'
sudo systemctl stop dnf-makecache.service
sudo cp --preserve=mode,ownership,timestamps "$metadata_checkpoint/rocky.repo" /etc/yum.repos.d/rocky.repo
sudo cp --preserve=mode,ownership,timestamps "$metadata_checkpoint/rocky-extras.repo" /etc/yum.repos.d/rocky-extras.repo
sudo rm -- /etc/systemd/system/dnf-makecache.service.d/daemon-cache-bounds.conf /usr/local/lib/daemon/repository_policy.py
sudo systemctl daemon-reload
sudo systemctl cat dnf-makecache.service
```

Rollback reinstates the prior mirror behavior and unbounded vendor timeout; it may restore the original failure. The command sequence is documented, not a claimed live rollback exercise. Existing metadata and historical findings are preserved. The native verification-only installer was executed on the deployed system; a clean Wazuh host build remains separate acceptance work.
