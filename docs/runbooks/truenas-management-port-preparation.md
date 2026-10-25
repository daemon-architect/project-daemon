# Additional TrueNAS management access

Verified 2026-10-24. The newly connected Dell R640 now serves a rendered TrueNAS login page through RelayX port 41 on management VLAN 80. The active management NIC was correlated by its DHCP lease and switch MAC entry. Port 42 learns the second NIC. Both links negotiate 1 Gbps; they are independent access ports, not a bond.

## Implemented connection

Ports 41/42 were previously reserved tagged-only trunks. They now admit untagged management VLAN 80 traffic with ingress filtering and hardware forwarding enabled. Their tagged memberships in the other VLANs were removed. Labels identify the R640 primary management and second NIC. Caladan's verified four-member bond on ports 35/36/39/40 remains intact.

## Verified outcome

HTTP and HTTPS returned 200. An existing Chromium browser rendered the TrueNAS page title, username/password fields and Log In button. No credentials were entered. Initial certificate verification was bypassed only for the discovery probes: enterprise PKI trust, DNS naming, static addressing, administrative enrollment and storage provisioning are not claimed complete.

The second NIC is visible at the switch; it has not been bonded or established as a tested failover path. No pools or NAS data were changed. The assigned management address is retained in local operational records rather than embedded in this reusable guide.

## Corrected discovery evidence

An earlier device named TruNas2 was incorrectly treated as the NAS candidate. Its DHCP vendor-class identifies Dell iDRAC. That device's incomplete DHCP handshake and association with Caladan's bond were a separate issue, not evidence that the R640 owned a Caladan bond member. The earlier port-preparation record is superseded by this verified web-access result.

A bounded 12-second software-forwarding diagnostic preserved the bond's physical links and restored hardware offload. Temporary software-forwarding diagnostics on ports41/42 were also removed. All four Caladan members remained active. No broad switch reset, firewall opening or credential change was used.

## Recovery and next acceptance

Protected local bridge checkpoints retain prior port and VLAN settings. Rollback changes only affected memberships and port settings, not the whole switch configuration. Remaining provisioning requires authorized NAS administration, deliberate addressing/DNS/certificate choices, and storage planning; network reachability is complete, full NAS provisioning is not.
