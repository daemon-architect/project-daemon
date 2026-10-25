# Phoenix consoles across Forge hosts

Previously, the gateway validated a VM against cluster inventory but read its configuration and opened its serial/VNC transport on Forge-01. This overlay uses the verified owning node for configuration and console transport. Single-use tickets carry that node; the existing stream-time revalidation rejects a changed owner instead of silently using a stale destination.

Both hosts passed SSH authentication and strict host-key checks. A real running Forge-01 guest returned the same console mode before and after deployment. The console gateway is active. Forge-02 has no guests, so graphical/serial routing there has unit-test coverage, not live guest acceptance. No console was opened solely to claim acceptance and no application VM was restarted.

## Dependencies and safeguards

Requires the existing Python/aiohttp console gateway, its protected broker authentication, cluster resource reads, SSH identity and pinned host keys. Existing user authorization, identity/name/state/template checks, ticket expiry, session limits, stream protocol checks and cleanup remain intact. The API wrapper has no Forge-01-specific literal; inventory already resolves nodes with the [inventory overlay](../phoenix-node-inventory/README.md).

The root-owned node map allows only Forge-01 and Forge-02. An unknown node or invalid destination is rejected. This does not create a new user identity or disable SSH host-key verification. Obtain each host key through an independently trusted management connection; do not trust an unauthenticated key scan. The deployment added Forge-02's public host key from established pinned management access, backed up the previous trust file, and verified hostname using the console's existing identity.

## Installation

This is an overlay for the existing gateway, not a complete Phoenix installer. Copy `patch.py`, `install.py`, `action_guard.py`, and both test files into a protected directory on the controller. Create `/root/console-nodes.json` with mode 0600, replacing these placeholders with verified SSH destinations:

```json
{
  "forge-01": "root@<FORGE01_VERIFIED_SSH_HOST>",
  "forge-02": "root@<FORGE02_VERIFIED_SSH_HOST>"
}
```

From the copied directory:

```sh
python3 -m unittest discover -s . -p 'test_*.py'
sudo python3 install.py /root/console-nodes.json
sudo python3 action_guard.py
systemctl is-active phoenix-console.service
```

The installer verifies both transports and compares a real current guest lookup before writing the gateway. It defers when established gateway connections or child processes are detected. Installation briefly restarts only `phoenix-console.service`; outstanding unused tickets become invalid and must be requested again. A connection could arrive between the final check and restart, so use a quiet maintenance interval. It restores the previous source and node map if installation fails and restarts the restored service if it had changed.

The action guard requires the operations worker to be inactive, confirms its deployed executable, and is loaded on its next scheduled invocation. No operations job is submitted by installation.

## Actions remain bounded by acceptance

Power/snapshot/backup/resource and other per-guest worker actions still depend on Forge-01-local helpers and storage. The added owner guard explicitly rejects guests on another node before those actions execute. This preserves the current UI's Forge-01 target scope and prevents a future move from silently misrouting an action. It does not make Forge-02 guest operations available. Bulk/range workflows and terminal routing require their own dependency acceptance before broadening scope.

Next acceptance: a separately authorized canary with validated VLAN, storage, backup and restore paths; real console and guest-agent checks; then node-aware action/task tracking. Matching bridge names alone are insufficient: isolated bridges are host-local and capture interfaces are not present on both hosts.

## Verification and rollback

Six focused tests cover both node routes, serial/graphical lookup, wrong identity, stopped/template guests, unknown nodes, malformed destinations, preservation of strict SSH options, repeated installation rejection and the fail-closed action guard. See `verification.json` for live limits. Synthetic test fixtures are not deployed guests.

Retain the exact checkpoint paths printed by installation. During a quiet console interval:

```sh
sudo cp /opt/daemon/phoenix/checkpoints/<CONSOLE_CHECKPOINT>/console_gateway.py /opt/daemon/phoenix/execution/console_gateway.py
sudo systemctl restart phoenix-console.service
sudo cp /opt/daemon/phoenix/checkpoints/<ACTION_CHECKPOINT>/worker.py /opt/daemon/phoenix/execution/worker.py
```

Before restoring the action worker, confirm it is inactive. Restore the prior node map from the console checkpoint if one existed; otherwise remove the newly introduced map after restoring the old gateway. The SSH pin can remain trusted; to revert it, restore the protected trust-file checkpoint after reviewing any subsequent host-key changes. Never publish raw checkpoints or protected broker configuration.
