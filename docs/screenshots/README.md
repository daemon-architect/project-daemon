# Phoenix screenshots

Genuine captures of the deployed Phoenix interface, collected 2026-10-15 (America/New_York). Sensitive address/domain/account text was replaced in the local browser before capture; the production application was not changed. These are observations at capture time, not permanent health guarantees. Images were visually reviewed and checked for textual PNG metadata before export.

## Observed Network Atlas

![Observed Network Atlas](phoenix-atlas.png)

Route: `/#topology`, Observed network, Topology layer, all environments, all power states. Shows the actual configured Enterprise, Range, Sandbox and DMZ inventory. Dots represent the UI's observed power/reachability status; the screenshot alone does not prove segmentation or connectivity. Implementation: Phoenix `command.js`, compact topology rendering.

## Storage connectivity evidence

![Caladan storage paths](caladan-storage-paths.png)

Route: `/#topology`, expanded workspace, Caladan connection paths. Shows four negotiated 1 Gb LACP members between RelayX and Caladan. Aggregate capacity is up to 4 Gb across distributed connections; a single connection remains limited to 1 Gb. The dotted blue Forge path is logical storage access, not link-health telemetry. The removed 10 Gb NIC is not represented as active. Implementation: Phoenix `command.js` storage path view.

## Pending captures

Automated investigation results, operations/audit, baseline recovery and media workflows need separate review before export. No existing raw screenshot directory was uploaded.
