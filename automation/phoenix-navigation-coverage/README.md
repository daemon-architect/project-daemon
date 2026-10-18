# Phoenix navigation and telemetry health

Deployed 2026-10-17. Phoenix now exposes sixteen destinations without accordion navigation. Explore contains Overview, Network atlas, Systems, Services and Availability. Investigate contains Security coverage, Events & investigations, Security Onion and Network scans. Operate contains Environment controls, Jobs & recovery and Range exercises. Media contains Plex and Live TV; Records contains Changes & documentation and Git.

Security coverage has a direct route, `/#security-coverage`. Systems resets to machine inventory; Git opens its records view. Existing controls, authentication, API boundaries and legacy routes are retained. The sidebar can still collapse. No additional front-end dependency or service was introduced.

## Collection-health checks

The existing read-only infrastructure observer evaluates coverage on each collection. It checks stale agent observations, disconnected registrations, unavailable/stale log-collector counters, current dropped events, unavailable package inventories and forwarded-source coverage. Confirmed stopped guests are exempt only while inventory is fresh. A zero-event interval is not an outage. Historical cumulative drops are not counted as current loss. Forwarded sources silent for 24 hours require review; this is not proof of disconnection.

The result is displayed above the per-system coverage table. This is an automatic Phoenix warning surface, not a newly configured email/pager delivery channel. Agent connection, local collection, alert production, indexing and configuration assessment remain distinct claims. End-to-end synthetic alert and index verification across every source is still pending. Agentless appliances do not gain native package inventory, FIM or SCA from forwarded syslog.

## Implementation and rollback

`coverage_health.py` resides beside the existing execution collector. The integration patch adds it to the existing collector and modifies the UI; apply only to the matching revision using `git apply --check --unidiff-zero` first. Navigation styles are appended to the existing served `command.css`; `navigation.css` preserves that standalone source. Do not apply to an unknown live revision. Production deployment checked original SHA-256 values and backed up replaced files before atomic per-file writes. No services were restarted and no routing, firewall, password, Plex or guest-power changes were made.

Rollback restores command.js, command.css, index.html and cerberus_status_monitor.py from the timestamped navigation-coverage backup under `/var/backups/daemon/`, then reloads the browser. The unreferenced evaluator may remain until cleanup.

## Verification

Nine deterministic tests cover quiet sources, historical versus current drops, stale observations, fresh offline exemptions, stale inventory and missing forwarded watches. Authenticated browser checks verify all destinations, Systems and Security coverage routes, evidence remaining expanded through refresh, sidebar collapse and mobile JavaScript errors. See verification receipts for the exact tested result. No operational action was executed from the UI tests.

## Remaining work

Verify alert processing and index arrival with controlled benign test events; connect deduplicated coverage transitions to the established notification pipeline; assess appliance drift and failed SCA checks individually. These are not claimed complete by this change. Scanner dependency remediation from the preceding work is separate and remains pending review.

## Inventory evidence caveat

The manager reported old package-row timestamps, but its hourly syscollector had recent successful scan completions. Package-row age is therefore not used as a failed-scan signal. The available SQLite syscollector scan checkpoint was zero; reliable per-host scan completion and indexed-event coverage remain separate follow-up work. The warning was corrected before publication.

## Screenshot

`navigation.png` is a genuine deployed sidebar capture from 2026-10-17 local time. It proves the visible destination grouping and selected Security coverage route, not monitoring effectiveness. The image was visually reviewed; it contains navigation labels only and no addresses, accounts, events or credentials.
