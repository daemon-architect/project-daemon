# Additional TrueNAS management port preparation

2026-10-24: RelayX ports 41 and 42 were changed from reserved tagged trunks to untagged management VLAN 80 access ports. Other VLAN memberships were removed for these two ports. Ingress filtering and hardware forwarding are enabled. Original bridge configuration is retained in a protected local checkpoint.

Caladan's existing bond on ports 35, 36, 39 and 40 was preserved. Both switch and NAS reported all four members active; the NAS reported synchronized collecting/distributing states.

## Acceptance remains incomplete

The newly connected server's physical identity on ports 41/42 is not yet proven. Recent link activity made these candidate ports, but no client MAC was learned there after access-port trials and brief renegotiation. A candidate TrueNAS MAC remains learned through the existing storage bond. DHCP discovery/offer retries were observed, without a completed lease; the candidate web address remains unreachable. This is port preparation, not a successful server deployment. No storage pools, server credentials or NAS configuration were changed.

Temporary software-forwarding diagnostics were removed; hardware forwarding was restored. Complete acceptance requires confirmed NIC-to-port mapping, an accepted management lease, and reachable TrueNAS web management. Do not change the verified storage bond based on the ambiguous MAC entry.

Rollback restores the affected port settings and VLAN memberships from the protected local checkpoint, preserving other bridge members. No whole-switch reset is required.
