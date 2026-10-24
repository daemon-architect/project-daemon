# 24 October topology evidence

Read-only collection through existing authorized access. No guests were started, no network setting changed and no scan or failover test ran.

- `forge-path-evidence.json`: actual Forge kernel interfaces/routes and RelayX forwarding-table correlation, negotiated link and VLAN membership. Physical MACs were compared in memory and removed from the result.
- `storage-routes.json`: configured network-storage protocols and route interfaces, without server addresses, share paths or credentials.
- `nas-evidence.json`: allowlisted current collector fields; NAS switch-port mapping dates remain distinct from fresh link observations.
- `range-inventory.json`: selected guest resource/network metadata. All selected guests were stopped; guest service/OS functionality was not tested.
- `guest-inventory.json`: all 41hypervisor VM records, including 11running guests and 3templates. Max memory/disk fields are hypervisor metadata, not used storage or guaranteed dedicated capacity.
- `collect.py`: actual correlation worker with local NAS addresses replaced by explicit placeholders. It depends on existing authorized `tls_logging`, `remote_controller` and RelayX access helpers retained inside the lab. It is not a standalone fresh install script. Populate the two placeholders locally, review scope, then run from the established operations workspace. It writes only its sanitized receipt; no production configuration changes. Failures stop rather than guessing a port.

The SVG is a documentation diagram derived from these observations, not a screenshot or live health monitor. Physical link speed is not benchmark throughput. The earlier UI captures remain dated evidence of their earlier build.

For independent read-only validation on Forge use `ip -d link show nic5`, `ip -d link show vmbr0.80`, `bridge link show dev nic5` and `ip route get REPLACE_WITH_LOCAL_NAS_ADDRESS`. On RelayX inspect `/interface ethernet monitor sfp-sfpplus4 once`, `/interface bridge port print detail where interface=sfp-sfpplus4`, and `/interface bridge vlan print detail`. Read forwarding-table identity locally; never export raw addresses or secret-bearing configuration. Retain the observation time and actual source identity. No rollback is necessary for these reads.
