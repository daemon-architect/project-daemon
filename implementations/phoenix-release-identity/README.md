# Phoenix R69.3: deployed version versus source snapshot

Work queue previously presented the reminders registry's old R66 source snapshot as the current Phoenix version, even though the served interface was R69.2. R69.3 uses a single `PHOENIX_UI_VERSION` constant for the actual footer and Work queue. The existing R66 Git release and 53-file count remain explicitly labeled **Source snapshot R66** and **53 files in that snapshot**. No historical tag, task data or acceptance record was rewritten.

![Current version and separately labeled historical snapshot](release-identity.png)

This genuine cropped header was captured from authenticated deployed `/#workqueue` on 27 October 2026 Eastern. It contains no substituted text. The final pixels and PNG chunks were reviewed. The [live receipt](verification.json) covers 1600- and 390-pixel widths, the existing eleven Enterprise boot decisions, zero observed JavaScript errors, missing snapshot handling and HTML escaping. It is not a physical-phone or certificate-trust test; Chromium used an explicit TLS exception. No infrastructure operation or service restart was triggered.

## Source and build order

[release-identity.js](release-identity.js) is the actual renderer and shared version constant. [install_release_identity.py](install_release_identity.py) is the exact root upgrade entry point used on CTRL. It depends on the accepted [R69.2 recovery release](../monitoring/enterprise-boot-recovery/README.md) and exact reviewed R69.2 command asset SHA-256. Debian 13/Python 3.13.5 were used; no package installation is required.

The installer changes the existing Work queue banner and footer to share the new constant, copies only public HTML/JS/CSS assets into a distinct R69.3 directory, records the three actual asset hashes and atomically changes the existing web symlink. It retains R69.2 for rollback. The current API and its historical source registry are unchanged. There is no new endpoint or poller.

On CTRL, from this component directory:

```sh
python3 -c 'import json,pathlib,sys; json.dump({"fragment":pathlib.Path("release-identity.js").read_text()},sys.stdout)' | sudo python3 install_release_identity.py
readlink -f /opt/daemon/phoenix-next/web
python3 -m json.tool /opt/daemon/phoenix-next/web/release.json
```

Require Work queue to show R69.3, its old link to say Source snapshot R66, the footer to use the same current constant, and Security coverage to retain native boot/archive decisions. Stop if the prior active release or source digest differs; review concurrent changes rather than altering the guard hash. Missing snapshot information must not hide the current UI version. Dynamic snapshot text is escaped and the release link remains on the fixed authorized GitHub repository.

For a subsequent release, update the single frontend constant, the native release manifest and asset cache tag together. The snapshot registry records separately exported source history and is not the product version. A constant and manifest consistency check belongs in that release's acceptance.

Rollback on CTRL: confirm `web` still resolves to the R69.3 directory created by this installer, then atomically replace only that symlink with a new symlink to its recorded R69.2 target. Reload the browser and verify the restored asset hashes. Do not overwrite a later release or restart applications. This is a narrow existing-UI upgrade; complete clean Phoenix bootstrap remains outside its scope.
