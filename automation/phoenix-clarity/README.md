# Phoenix clarity release R49

The overview now puts ongoing service checks, Enterprise update status and media pipeline evidence together below the preserved Proton route. Each summary reports its observation time and links to the relevant workspace. Stale or missing observations are explicitly unavailable. Media warnings include collector reasons instead of only a count. Environment scope applies to service checks; shared update and media scope is stated separately.

Reduced connection headline and icon size, metric typography and spacing. Removed the duplicate update banner. Atlas geometry, network policy, action authorization, existing overlays and application services are unchanged. Records now links directly to the private GitHub Project board and local Work queue.

R48 was an intermediate deployed and browser-verified clarity build. The operator then requested removal of temporary migration progress from the permanent overview. R49 removes that progress summary and its extra overview source request; migration remains in operational records/work tracking and existing failure alerting. R48 artifacts and manifest are retained as historical evidence, not the current recommendation.

## Source and deployment

- `clarity.js`: evidence-backed summary renderer with freshness gates.
- `clarity.css`: typography and responsive layout overrides; no Atlas geometry selectors.
- `build.py`: guarded transformation of the verified R47 frontend into R49.
- `R48-*`: retained intermediate transformation assets and its acceptance receipt.
- `live-acceptance.json`: final desktop/mobile navigation and rendering checks.
- `overview-R49.png`: real deployed overview; address/identity redaction applied before capture and pixels reviewed. No personal media titles or credentials are included.

This is a reproducible transformation, not a standalone clean Phoenix installation. The full R47 base and existing API/data collectors are prerequisites; complete source/configuration bootstrapping remains tracked in the rebuild issue.

Stage a copy of the verified R47 web tree, then apply:

```bash
python3 build.py /path/to/staged-web /path/to/these-assets
```

Stop if source assertions fail. Do not apply over arbitrary later releases. Browser-preview staged assets against authorized real data before deployment. The accepted deployment creates a new immutable release directory, saves the previous web target and release metadata, fingerprints frontend/API code, updates the reminder API release metadata and atomically switches the web symlink. No API restart was required. The API metadata and persistent header both identify R49.

## Validation and rollback

Authenticated preview and live checks passed: three ongoing summaries; no migration-progress summary; Availability navigation; Records board link with safe external-link attributes; 26px desktop connection heading; no duplicate update banner; single-column mobile summaries; no mobile horizontal overflow; release dialog; zero JavaScript errors. These are UI checks, not proof that underlying media warnings or update holds have been resolved.

The retained rollback checkpoints are under `/var/lib/daemon/phoenix-clarity-checkpoints/`. Each has `previous-web.txt` and `release.json`. Select and verify the exact checkpoint, restore its release metadata and atomically point `/opt/daemon/phoenix-next/web` to the recorded previous immutable release. Recheck authenticated navigation and manifest hashes. Preserve runtime records and do not delete prior builds, published tags or evidence. R47 remains available as the pre-change layout; R48 is the intermediate layout.

One additional cached data source, media pipeline status, is requested on the overview. Existing freshness/polling behavior and interaction guards remain in place. The work did not claim a measured load-time improvement or complete redesign of every workspace.
