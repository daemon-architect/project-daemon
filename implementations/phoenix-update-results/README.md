# Phoenix R61: readable update results

The result column previously forced all text onto one line. Long activation descriptions squeezed neighboring columns and made the table difficult to read. R61 wraps descriptions and uses a fixed table layout with stable job/result column proportions. Paragraphs use normal word wrapping. Small screens scroll within the table rather than widening the page; cells retain readable widths.

The header, release history, script footer, cache identifiers and checksum manifest agree on R61. No backend, permissions, update scheduling or service restart changed. Existing R60 remains the rollback release.

`ui.patch` is the exact scoped CSS and footer change. Apply only after comparing the corresponding source. Deploy through a copied versioned release and atomic web symlink switch; regenerate the release manifest and preserve metadata ownership. Restore the previous release symlink and its matching release metadata from the recorded controller checkpoint to roll back. Never mix frontend versions and release metadata.

Authenticated deployed browser checks passed at 390, 768 and 1440 pixel widths: normal result wrapping, fixed column layout, first-column width at least 90 pixels, no page-wide horizontal overflow and zero JavaScript errors. No operational controls were executed by the layout test. Browser tests ignored certificate validation, so these are layout checks rather than trust-chain acceptance.
