# Deployment, operations and rollback

## Targets and prerequisites

Observed 31 October 2026:

| Host | OS / Python | Observed vCPUs / memory |
|---|---|---|
| PLEX-01 | Rocky Linux 10.2 x86-64 / Python 3.12.15 | 16 / 16,036,080 KiB |
| MEDIA-OPS-01 | Rocky Linux 10.2 x86-64 / Python 3.12.15 | 4 / 7,793,948 KiB |
| MEDIA-DOWNLOAD-01 | Rocky Linux 10.2 x86-64 / Python 3.12.15 | 4 / 7,793,952 KiB |

The worker itself has a 128 MiB/20% CPU budget; these VM observations are not minimum sizing recommendations. Existing systemd, Python standard library, `/proc`, the named services, management access and package/firmware client tools are prerequisites. No dependency installation is included. The controller warning overlay uses the existing Debian 13/Python 3.13.5 producer and existing kernel/hold helpers. Preserve protected configuration and original integrity baselines.

Before deployment inspect `MainPID`, `ActiveState`, `PartOf`, `BindsTo` and `PropagatesStopTo` for the three units. Verify current application/SSH/NetworkManager PIDs, no package or firmware client, stable mounts and existing telemetry. The worker repeats its checks; these are moment-in-time admission checks, not an atomic lock shared with every external package process. An update racing the operation can still produce a new retained mapping; the existing library observer must continue checking it.

## Test from Git

From this component's source directory:

```sh
python3 -B -m unittest -q \
  test_auxiliary_activation.py test_activation_notice.py \
  test_core_activation_probe.py test_update_hold_policy.py
```

Expected: 32 passes. The kernel and update-hold modules/tests are unchanged preserved dependencies; installing them again is unnecessary. The warning test rejects a false marker claim when a newer installed kernel is the actual cause.

## Install on each authorized media host

Copy only the reviewed source/unit files to a protected local staging directory. Run these commands from this component directory on each target. Stop if any destination already contains an unreviewed deployment; do not overwrite it blindly.

```sh
sudo test ! -e /etc/daemon/library-activation.json
sudo install -d -m 0700 /var/lib/daemon/library-activation
sudo install -d -m 0755 /etc/daemon
sudo install -m 0755 -o root -g root source/auxiliary_activation.py /usr/local/sbin/daemon-media-library-activation
sudo install -m 0644 -o root -g root source/daemon-media-library-activation.service /etc/systemd/system/daemon-media-library-activation.service
sudo install -m 0644 -o root -g root source/daemon-media-library-activation.timer /etc/systemd/system/daemon-media-library-activation.timer
sudo python3 -B - <<'PY'
import hashlib,json,pathlib
p=pathlib.Path('/etc/daemon/library-activation.json');assert not p.exists()
machine=pathlib.Path('/etc/machine-id').read_text().strip()
p.write_text(json.dumps({'schema':1,'machine_id_sha256':hashlib.sha256(machine.encode()).hexdigest()}));p.chmod(0o600)
PY
sudo restorecon /usr/local/sbin/daemon-media-library-activation
sudo systemd-analyze verify /etc/systemd/system/daemon-media-library-activation.service /etc/systemd/system/daemon-media-library-activation.timer
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-media-library-activation.timer
sudo systemctl start daemon-media-library-activation.service
```

Keep the actual machine identity/configuration inside the network. Check the installed three file hashes against `source-index.json`; inspect the receipt locally. Successful oneshot state is `inactive` with `Result=success` and `ExecMainStatus=0`, not a continuously running service. The timer should be active with a future deadline. Initial native acceptance changed all nine auxiliary processes. The first naturally scheduled follow-up completed with no changes, proving that current processes are left alone.

```sh
systemctl show daemon-media-library-activation.service -p Result -p ExecMainStatus -p ExecMainStartTimestamp
systemctl show daemon-media-library-activation.timer -p ActiveState -p LastTriggerUSec -p NextElapseUSecRealtime
sudo cat /var/lib/daemon/library-activation/current.json
```

A `deferred` or `attention` receipt is not completed activation. Check dependency/client/cooldown reasons and current process mappings. The next timer retries within the same bounded policy. Failure is not silently changed to success. Do not accept a new AIDE baseline to clear unrelated findings.

## Correct the controller's warning cause

`source/patch_readiness.py` makes an exact narrow transformation of the existing readiness producer. It checks the before/after hashes in `source-index.json`; a different base must stop. Retain the existing producer's ownership/mode and a root-readable rollback copy. From this component on CTRL:

```sh
sudo install -d -m 0700 /var/backups/daemon/activation-notice-checkpoint
sudo cp --preserve=mode,ownership /usr/local/sbin/daemon-internet-update-control /var/backups/daemon/activation-notice-checkpoint/producer.original
sudo python3 -B source/patch_readiness.py --input /usr/local/sbin/daemon-internet-update-control --output /var/backups/daemon/activation-notice-checkpoint/producer.candidate
sudo install -m 0644 -o root -g root source/activation_notice.py /usr/local/libexec/daemon_activation_notice.py
```

Only when the producer unit is inactive, install the candidate atomically using the current destination metadata:

```sh
sudo python3 -B - <<'PY'
import hashlib,json,os,pathlib,stat
m=json.loads(pathlib.Path('source-index.json').read_text());p=pathlib.Path('/usr/local/sbin/daemon-internet-update-control');c=pathlib.Path('/var/backups/daemon/activation-notice-checkpoint/producer.candidate')
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['readiness_before_sha256'];assert hashlib.sha256(c.read_bytes()).hexdigest()==m['readiness_after_sha256']
st=p.stat();tmp=p.with_name(p.name+'.notice-pending');assert not tmp.exists();tmp.write_bytes(c.read_bytes());tmp.chmod(stat.S_IMODE(st.st_mode));os.chown(tmp,st.st_uid,st.st_gid);tmp.replace(p)
PY
sudo systemctl start --no-block daemon-internet-update-control.service
sudo systemctl start --no-block daemon-autonomy-observer.service
```

The readiness job writes existing short-lived update permits only after its unchanged recovery/maintenance gates; it does not install packages. Verify its real completed result and the current Phoenix Updates view. The live review went from seven attention messages to four genuine kernel warnings after the media process findings cleared. A newer installed kernel must remain pending until actual boot activation. No automatic reboot policy was introduced.

## Approved NetworkManager maintenance

`source/network_activation.py` is the actual one-shot implementation used under explicit approval on these three media guests. Its persistent wired profiles, application PID and configuration comparisons passed; 63 kernel-state samples remained equal. It neither brings interfaces down nor edits profiles/routes/rules. NetworkManager documents saved connection state on restart in its [configuration reference](https://www.networkmanager.dev/docs/api/latest/NetworkManager.conf.html). This behavior is not a guarantee that a restart can never interrupt a client.

Run only in an explicitly approved network-service maintenance window, one authorized host at a time:

```sh
sudo python3 -B source/network_activation.py
```

Do not add it to the auxiliary timer, call `nmcli connection down`, reboot guests or alter management paths to make its preconditions pass. Stop the cohort on a mismatch. Recheck application availability through existing monitoring and verify the runtime-library observer, not just `systemctl is-active`.

## Rollback and remaining activation

To stop the new automatic behavior without disturbing active workloads:

```sh
sudo systemctl disable --now daemon-media-library-activation.timer
```

Wait for an already running job to finish; inspect its receipt rather than force-stopping a service transaction. Check destination hashes against the manifest before removing only this component's three installed worker/unit files, then `systemctl daemon-reload`. Retain private receipt/history/configuration for investigation. Do not delete media, scan results or security baselines. Code rollback does not restore vulnerable library mappings or undo successfully applied package fixes.

For the warning overlay, verify the current producer equals the recorded after-hash and the saved original equals the before-hash. With its observer unit inactive, atomically restore the original metadata/content, then remove only the newly added notice module and queue the existing observer. Stop on any intervening source change; do not overwrite unrelated improvements. The corrected warning can also remain installed while auxiliary automation is disabled.

Forge's newer kernel and four retained-code processes—including virtual TPMs—need a separate coordinated host/guest activation plan with current backups, storage/key dependencies, protected management, orderly shutdown/start order and application/recovery acceptance. No live TPM reset, firewall restart, host/VM reboot or kernel acceptance was performed by this component. Sustained absence and full clean rebuild are not established by its first scheduled success.
