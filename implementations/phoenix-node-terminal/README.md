# Node-aware Phoenix guest terminals

The terminal broker previously validated guests against the cluster but executed their guest-agent commands through Forge-01. The broker now resolves the uniquely matching running, non-template guest's owner and selects that host's verified SSH destination. The existing command allowlist, input validation, expected-name check, API authorization and broker authentication are preserved.

This follows the [console node-map deployment](../phoenix-node-console/README.md) and [inventory routing overlay](../phoenix-node-inventory/README.md). It does not make power, backup or migration actions available on Forge-02.

## Dependencies and installation

This is an upgrade overlay, not a clean Phoenix installer. Requires Python 3, the deployed terminal broker and systemd service, existing authorized SSH identity with strict host-key verification, and the root-readable `/etc/daemon/phoenix-console-nodes.json` introduced by the console deployment. That shared map contains verified destinations for Forge-01 and Forge-02 only. Do not trust an unauthenticated host-key scan.

Copy `patch.py`, `install.py` and `test_patch.py` into a protected directory on the controller. Run:

```sh
python3 -m unittest discover -s . -p 'test_*.py'
sudo python3 install.py
systemctl is-active phoenix-terminal.service
```

The installer checks both SSH destinations against their expected hostnames, compares the original and candidate read-only cluster-resource queries, and defers if the terminal broker has established requests or child processes. It restarts only `phoenix-terminal.service`. Use a quiet maintenance interval: a request could arrive between the final check and restart. A failure restores the previous source and restarts the restored broker.

The cluster resource query retains its existing transport. Guest commands use the live owner at the authoritative broker, not a client-supplied destination. Unknown nodes, ambiguous guests and malformed destinations are rejected. No arbitrary node or SSH target is added to the client API.

## Acceptance and limits

Four focused tests cover both node routes, unchanged command forwarding, stopped/template/name mismatches, unknown nodes, invalid destinations, strict host-key options and repeated-install rejection. Live checks verified both transports and unchanged identities for all 41 resources. The terminal service is active. No guest command, VM restart or migration was executed for this acceptance.

Forge-02 has no guests. Real terminal execution there remains pending a separately accepted canary, along with guest-agent, network, storage and backup acceptance. Existing role/command validation is retained by the narrow source transformation; these tests are not a complete authorization penetration test.

## Rollback

Use the checkpoint printed during installation, during a quiet interval:

```sh
sudo cp /opt/daemon/phoenix/checkpoints/<TERMINAL_CHECKPOINT>/terminal_broker.py /opt/daemon/phoenix/execution/terminal_broker.py
sudo systemctl restart phoenix-terminal.service
systemctl is-active phoenix-terminal.service
```

Retain the shared node map while the console gateway uses it. Do not remove that dependency as part of terminal rollback. Raw source checkpoints remain protected locally and must not be published.
