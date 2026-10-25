# Node-aware Phoenix guest inventory

The cluster resource list already covered both Forge hosts, but guest configuration reads and guest-agent calls were tied to Forge-01. This overlay resolves the configuration path and read-only guest-agent API from the guest's actual node. It preserves the existing configuration-field allowlist, address filtering, five-second guest-agent timeout and guest-state checks. It does not collect VM descriptions or credentials.

## Dependencies and installation

This is an upgrade overlay for the deployed Phoenix infrastructure collector, not a clean Phoenix installer. Requires Python 3, the existing controller inventory module and service, established authorized read access to Proxmox, and the cluster's shared `/etc/pve/nodes` filesystem. Allowed nodes are explicitly Forge-01 and Forge-02; an unknown node is rejected rather than routed to a default host.

Copy only `patch.py`, `install.py`, and `test_patch.py` into a protected working directory on the Phoenix controller. From that directory:

```sh
python3 -m unittest discover -s . -p 'test_*.py'
sudo python3 install.py
systemctl status phoenix-inventory.service --no-pager
```

The installer validates the candidate collector before writing production code. It requires unchanged guest identities, configurations and previously observed addresses, then refreshes inventory. It stops on incompatible source structure, duplicate installation, guest changes or address regressions. Investigate a genuine concurrent guest change before retrying. No application service or VM restart is required.

## Acceptance and scope

Five tests exercise both node paths, agent routing, invalid-node and identity rejection, timeout preservation and repeat-install rejection. The live receipt records current guest/configuration/address parity. A successful inventory refresh is not proof of console, power, backup, migration or storage readiness on Forge-02. That host currently has no guests; its actual guest-agent acceptance remains pending a separately accepted canary.

Upstream: Proxmox resource inventory, cluster configuration filesystem and guest agents. Downstream: Phoenix inventory, guest network/address displays and consumers of the inventory snapshot. Existing physical-host resource collection and authorization controls are unchanged. A stopped guest or unavailable agent retains the existing unavailable/address-fallback behavior.

## Rollback

Use the exact checkpoint printed by the installer:

```sh
sudo cp /opt/daemon/phoenix/checkpoints/<CHECKPOINT>/original.py /opt/daemon/phoenix/api/infrastructure_inventory.py
sudo systemctl start phoenix-inventory.service
```

Verify the inventory refresh succeeds. Checkpoint files remain local and must not be published: they contain the prior complete application module.


Follow-up: [node-aware console routing and execution-owner guard](../phoenix-node-console/README.md) remove the console transport assumption while keeping guest actions bounded by accepted host dependencies.


Follow-up: [node-aware terminal routing](../phoenix-node-terminal/README.md) removes the terminal transport assumption while preserving the existing command allowlist.
