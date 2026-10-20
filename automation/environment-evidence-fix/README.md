# Phoenix R52 — traffic-path evidence freshness

Opening the Environment controls details prevented full-page redraws, intentionally preserving the operator's position. However, path evidence was never refreshed in place and its badge aged into an unexplained unknown state. Non-media paths also lacked source timestamps in the intelligence summary, while the display used inconsistent freshness limits.

The corrected renderer uses each path's existing checks and their original timestamps. Source-side boundary checks retain their 1,100-second lifetime; listener checks retain 180 seconds and Proton facts retain 45 seconds. Model timestamps do not substitute for missing source proof. The path section updates in place when the existing workspace poll returns, preserving the open details element. Expiration updates also replace old facts with explicit unverified text. Failed environment fetches mark the displayed path evidence stale.

The panel shows contributing check names, results, observation times and evidence lifetime. Range/Sandbox without source-side proof reads Not tested; management-listener checks remain partial and do not establish the full client/VPN route. No new scans, firewall changes, guest starts or outage tests were performed. This fixes evidence presentation, not the genuinely untested boundaries.

## Implementation

`paths.js` is the shared rendering fragment. `build.py` applies guarded changes to the preceding local frontend snapshots (`environment.js.before`, `intelligence.js.before`, `command.js.before`, `index.html.before`). Raw operational source snapshots are retained locally. It updates both renderers, adds an in-place refresh export, connects it to the existing authenticated workspace fetch and updates the module cache version. No additional polling endpoint or background service is introduced.

`deploy.py` requires the established private operations transport and passing preview receipt. It checks live source hashes, retains release metadata and the previous frontend target, copies an immutable R52 release, generates code fingerprints and atomically switches the frontend symlink. No API restart is needed. The local deployment receipt names the checkpoint. Rollback restores its release metadata and previous frontend symlink; retain the R52 manifest as historical evidence.

Browser acceptance covers the live model, keeping the section open across polling, explicit untested/partial explanations, and controlled checks demonstrating that a ten-minute-old boundary observation remains current within its 1,100-second limit while expired checks and failed refreshes do not claim success. Controlled checks are browser-only test inputs, not claimed network observations. Internal TLS trust is not audited by these browser tests.
