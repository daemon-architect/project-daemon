# Phoenix R60 — readable mobile navigation

Deployed and browser-verified on 2026-10-21. A desktop collapsed-sidebar preference persisted in local storage was also hiding navigation labels on phones. Later CSS rules overrode the earlier mobile exception, leaving icons and dots.

`ui.patch` scopes icon-only navigation to desktop widths above 700 CSS pixels. Mobile navigation always shows names, keeps left alignment and provides a minimum 44-pixel tap target. Existing links, environment permissions and desktop collapse preferences are unchanged. No JavaScript or API changes were needed.

## Deployment and rollback

Apply the reviewed CSS delta to the existing release's `command.css`. Create a new release directory rather than editing R59 in place. Update the HTML stylesheet cache key to `mobile-sidebar-R60`, displayed version, release link and retained-release ledger to R60; preserve the R59 ledger row. The deployment records a source manifest and updates the existing release metadata with original ownership preserved, then atomically switches the `web` symlink. No service restart is required.

The prior web target and metadata are retained in `/var/lib/daemon/patch-evidence-R60`. Rollback restores that metadata and atomically points `/opt/daemon/phoenix-next/web` to `/opt/daemon/phoenix-next/releases/phoenix-R59`. Do not change authentication or reset browser preferences to mask a styling defect.

## Verified behavior

`browser-verification.json` records live authenticated checks at portrait widths 320, 390, 430 and 700 pixels, each with expanded and collapsed preferences. All 18 labels were visible and unclipped. A navigation link changed route successfully; desktop collapse and expansion remained functional; no JavaScript errors occurred. Browser layout was allowed to settle after each viewport change. These are Chromium viewport tests, not a claim of physical-device testing.

![Deployed mobile navigation with visible names](mobile-nav.png)

The screenshot captures only Phoenix's actual mobile navigation at 390 pixels, scrolled to Records after selecting Changes & documentation. It contains no inventory, personal media, addresses or credentials. Other navigation groups remain horizontally scrollable as before.
