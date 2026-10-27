# Engineering decisions

[Home](../../README.md) · [Systems](../infrastructure/README.md) · [Connections](../infrastructure/connections.md) · [Automation](../reference/automation.md) · [Status](../CURRENT-STATUS.md)

These records explain the rationale supported by published implementation and acceptance records. They do not claim unrecorded alternatives were benchmarked. Each decision links the system, the actual mechanism and the consequence an operator must understand.

## Routing and provider VPN

**Requirement:** keep the operator's Wi-Fi/WG1 management access available while changing provider egress; prevent acquisition from falling back to the ISP identity. Ordinary Internet was explicitly allowed to fall back.

**Implementation:** Cerberus retains its remote-access tunnels and general fallback policy. Phoenix queues a saved profile identifier; the controller obtains media hold acknowledgements before a restricted receiver changes only pinned wg4 fields. Protected-configuration comparison, handshake/probe acceptance and rollback gate release the hold.

**Consequence:** a green Internet check cannot authorize acquisition; a profile upload cannot mean activation. Home WireGuard traffic enters its tunnel interface and cannot be treated as Wi-Fi merely because the device uses Wi-Fi physically. HTTPS exceptions use bounded IP answers and rule order, with shared-CDN and alternate-DNS limitations.

[System](../infrastructure/cerberus.md) · [Source walkthrough](../reference/automation.md#proton-profile-switching) · [Acceptance and recovery limits](../../automation/proton-activation/RECOVERY-VALIDATION.md)

## Switching and link aggregation

**Requirement:** protect switch management while preserving storage forwarding, Wi-Fi and passive capture. Keep Caladan and Forge-02 useful with their available working Ethernet interfaces.

**Implementation:** switch-local ordered input rules and tagged CPU admission; native VLAN bridge forwarding; separate Wi-Fi/TAP membership; Caladan four-member and Forge-02 two-active-member 802.3ad bonds. Interface labels and configured members are supplemented by carrier and LACP observations.

**Consequence:** aggregate capacity serves distributed flows; one ordinary flow remains bounded by a member. A host-only VLAN setting does not extend the switch trunk. Changing only one side of LACP can cut access. Same-VLAN storage is switched and does not automatically create Cerberus firewall events.

[RelayX](../infrastructure/relayx.md) · [Connections](../infrastructure/connections.md) · [Forge-02 accepted member-failure tests](../runbooks/forge-02-proxmox-installation.md)

The [native observer v2](../../implementations/relayx-health/README.md) replaces a fixed server-member list with critical-port plus configured Ethernet bond discovery. Version, count and membership travel in the same indexed receipt; controller parsing rejects incomplete/stale evidence. This closes the five-member monitoring gap without changing forwarding or adding another polling service.

## Storage and recovery

**Requirement:** encrypt Arrakis production without discarding recoverability, reclaim redundant originals only after acceptance, and bound backup history without deleting needed recovery references.

**Implementation:** encrypted Caladan recovery copy, snapshot/property/content and isolated restore checks, capacity-gated local encrypted copy, writer quiescence and coordinated consumer cutover. Original retirement then used exact checkpoint identities and current dependency/recovery gates. Recurring recovery checks compare the current expected snapshot GUID, rather than demanding migration-era snapshots forever. Native SOURCE retention follows source policy.

**Consequence:** metadata acceptance is not a full file/application restore. Encryption keys and configuration recovery are separate dependencies. Archive deletion does not free snapshot-held blocks immediately. SOURCE expiry cannot be undone by restoring NONE. RAIDZ2/RAIDZ3 redundancy does not protect against lost keys or a site failure.

[Arrakis](../infrastructure/arrakis.md) · [Caladan](../infrastructure/caladan.md) · [Verifier and retirement explanations](../reference/automation.md#rolling-recovery-verification)

## Compute and quorum

**Requirement:** reduce NAS boot dependency for core services and integrate the second physical host without claiming unsupported HA.

**Implementation:** accepted local boot placement for selected infrastructure guests; two Proxmox members plus an Arrakis-hosted qnetd witness. Node-scoped storage prevents cluster-wide definitions being mistaken for universal writable mounts. Forge-02 uses ext4/LVM over the existing PERC virtual disk; its CPU, memory and active links are independently documented.

**Consequence:** quorum does not supply storage, and a locally booted guest can still need a NAS application mount. Witness hosting shares site power/network and Arrakis availability. Automatic guest failover remains off; host-loss and wider guest-placement acceptance are separate work. Equal `local-lvm` or `vmbr2` names on different nodes do not identify shared resources.

[Forge](../infrastructure/forge.md) · [Witness procedure](../runbooks/forge-cluster-quorum.md) · [Node inventory](../../implementations/proxmox/rebuild-inventory/README.md)

## Phoenix and automation

**Requirement:** show current, attributable evidence without waiting for a page to trigger collection, and permit useful actions without granting the web process arbitrary administrator execution.

**Implementation:** scheduled collectors publish bounded cached observations with timestamps; UI/API expose provenance and stale states. Mutation requests enter constrained queues/brokers with prerequisite checks, scope, locking and retained result receipts. Independent freshness checks can re-enable allowlisted timers and queue read collectors under cooldown/daily limits.

**Consequence:** a queued request is not completed execution; a running collector is not fresh evidence; a fresh inventory is not indexed-log delivery. The watchdog's own stale state must remain visible. Three attempts/day and maintenance suppression bound recovery loops. Full unattended acceptance requires sustained observation and failure tests beyond component health.

[Phoenix](../infrastructure/phoenix.md) · [Watchdog explanation](../reference/automation.md#coverage-freshness) · [Unattended implementation](../../implementations/monitoring/unattended-workflows/README.md)

## Evidence and rebuild publication

**Requirement:** the repository must support reconstruction and explain why the implementation works, while keeping secrets and sensitive outbound material inside protected stores.

**Implementation:** system handbooks link connections, source, installed paths, schedules, guarded invocation, tests, acceptance, stop conditions and rollback. Dated observations remain distinct from current summaries. Placeholders describe required private inputs; they are not working credentials or a ready-to-run site clone.

**Consequence:** a source snapshot or passing unit test cannot establish a full rebuild. Missing native exports, service dependencies and isolated whole-environment acceptance must remain visible. Documented rationale should name the requirement and observed consequence; it must not invent an unrecorded performance result.

[Build & operate](../IMPLEMENTATION.md) · [Rebuild contract](../REBUILD-CONTRACT.md) · [Status](../CURRENT-STATUS.md)
