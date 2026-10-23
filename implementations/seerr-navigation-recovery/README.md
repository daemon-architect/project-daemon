# Seerr navigation recovery and internal CA access

Deployed and verified October 22, 2026, on the existing media-operations host.

Seerr's navigation service worker previously awaited navigation preload inside the same error handler as ordinary fetch. A rejected preload therefore returned the offline page without trying the network. The repair isolates the preload exception and attempts normal fetch; true network failures still use the offline fallback. Push notifications and application authorization remain unchanged.

The test reproduces this failure class with mocked browser events; it does not prove that preload rejection caused the reported iPhone incident. The phone's end-to-end recovery remains unconfirmed. Server-side HTTP success is not client acceptance.

A separate confirmed startup warning came from the service account being unable to traverse the internal-CA directory. The directory is now root-owned, group Seerr, mode 0710. Only directory traversal is granted; the public certificate bundle was already readable. No private keys or authentication settings were changed. The startup warning is absent after restart.

## Implementation and persistence

- `repair.py`: patches the recognized upstream service-worker block atomically, preserves a runtime-local original, and verifies CA readability as the service user.
- `test-worker.js`: four navigation cases: rejected preload plus healthy fetch; successful preload; absent preload; and both preload/network failing.
- `verification.json`: dated deployment and HTTPS acceptance, with the remaining client verification limit.

A root oneshot service runs before Seerr. It resolves the current runtime from systemd, so a release path change does not pin the repair to the previous version. Unknown upstream code is left untouched and reported as `upstream_changed_review_required`; this is a review condition, not a promise that every future upstream version is patched. A changed CA path or service identity also requires review.

## Deployment

Prerequisites: existing Seerr systemd service and account; a runtime beneath `/opt/daemon-seerr`; the existing public CA bundle; Python and runuser. Review these assumptions on another installation first.

1. Save the current service worker, directory owner/group/mode and systemd configuration in a root-only checkpoint. Do not include credentials in an exported checkpoint.
2. Run the regression test with the installed Node binary against a staged patched worker. Confirm the original fails the rejected-preload case and the patched worker passes all four cases.
3. Install the reviewed repair script:

```sh
sudo install -m 0700 repair.py /usr/local/sbin/daemon-seerr-compatibility
```

Create `/etc/systemd/system/daemon-seerr-compatibility.service`:

```ini
[Unit]
Description=Preserve Seerr navigation recovery and internal CA access
Before=seerr.service
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/daemon-seerr-compatibility
UMask=0077
```

Create `/etc/systemd/system/seerr.service.d/40-compatibility.conf`:

```ini
[Unit]
Requires=daemon-seerr-compatibility.service
After=daemon-seerr-compatibility.service
```

Then:

```sh
sudo systemctl daemon-reload
sudo systemctl start daemon-seerr-compatibility.service
sudo systemctl restart seerr.service
sudo systemctl is-active seerr.service
```

Verify `/sw.js` contains the recovery marker over trusted HTTPS, the login and public-settings API return 200, the CA warning is absent, and normal authenticated requests still work. Verify the affected phone separately. No firewall policy change is part of this repair.

## Rollback

Remove only the compatibility drop-in and oneshot unit installed above. Restore the service worker and CA directory metadata from the checkpoint, run `systemctl daemon-reload`, and restart Seerr. Restore against the same runtime version; do not overwrite a newer release with an old worker. The original CA permission warning may return when restoring the old permissions.
