# Phoenix R51 — appliance reporting destinations

The Security Onion coverage table now displays a reporting-destination column, not just an agentless badge. Arrakis, Caladan and RelayX show LOG-01 forwarding to Security Onion (ARGUS-01), and the LOG-01 collector reporting to Enterprise Wazuh (WAZUH-01). Cerberus shows the LOG-01 path to Security Onion and its separate native Wazuh agent path. Wazuh's main coverage table also names the destination beside the connection status.

Paths reflect the configuration verified on 19 October 2026. Security Onion receipts use current indexed host-log evidence and last-seen timestamps. Wazuh collection uses the existing authenticated infrastructure-security endpoint: source-file counters and arrival times for forwarded sources, native agent connectivity for Cerberus. A collection count does not establish Wazuh indexing. Missing, stale or partial observations are labeled unverified. A network sighting alone does not establish log delivery.

## Implementation and operations

`routes.js` formats routes and evidence without executing operational actions. `build.py` applies guarded edits to the preceding local `workbench.js.before`, `index.html.before`, and `command.js.before` snapshots. Raw source snapshots are retained locally, not included here. `deploy.py` requires the private operations transport and passing preview receipt; it checks source hashes, retains rollback copies, creates the immutable frontend, updates the two workbench assets and release manifest, and switches the frontend pointer. No monitoring configuration or services are changed.

One additional read of the existing infrastructure-security API accompanies each workbench coverage refresh. Failure of that request does not suppress Security Onion results; Wazuh receipt becomes unverified. Data is authenticated and same-origin, with no new external dependency or public endpoint.

Preview and live browser checks verify named destinations, agentless details, filtering and stale handling without JavaScript errors. The private deployment receipt identifies the rollback checkpoint: restore its workbench files and release metadata and switch the frontend symlink to its recorded previous target. Retain version manifests as historical evidence. No appliance rollback is needed because appliance configurations were unchanged.
