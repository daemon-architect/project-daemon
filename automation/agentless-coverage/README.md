# Phoenix R50 — explicit agentless appliance coverage

The Security Onion workbench identifies Arrakis, Caladan, Cerberus and RelayX as agentless appliances when no matching Elastic registration exists. The table, detail panel and clickable appliance count distinguish forwarded logs and network observations from endpoint telemetry and prevention. Unknown hosts remain unenrolled/unmatched rather than being silently treated as approved exceptions. A matching real registration takes precedence. Stale Fleet evidence is unverified, never presented as current protection.

Wazuh remains a separate coverage system: its existing source-forwarding rows already display Agentless through LOG. An actual Wazuh agent is not relabeled merely because Elastic Agent is absent. Inventory membership, collected logs, registered agents and prevention are separate claims.

## Implementation

`build.py` applies guarded replacements to the previous deployed workbench JavaScript. It expects local `workbench.js.before` and `index.html.before` inputs and produces corresponding patched files. These input snapshots are retained locally, not exported. `deploy.py` verifies original hashes, preserves the prior workbench and metadata, creates the immutable R50 frontend, writes the expanded release manifest, and changes the active frontend symlink. It requires the established private operations transport and successful preview acceptance. No endpoint installation, firewall change or service restart occurs.

## Validation and rollback

Preview and live browser checks use actual authenticated coverage data. Receipts verify all three requested appliance rows, detail limitations, the agentless filter, real-registration precedence, unmatched-host behavior and stale handling, with no JavaScript errors. Browser checks accept the existing internal TLS endpoint; they are not a certificate-trust audit.

The deployment receipt on the operations host identifies the root-only checkpoint. Rollback restores its two workbench files to `/opt/daemon/phoenix-soc/`, its release metadata to `/opt/daemon/state/phoenix/reminders/release.json`, and its previous frontend symlink target. Keep the R50 manifest as historical evidence. Do not restore endpoint or firewall settings: none changed.
