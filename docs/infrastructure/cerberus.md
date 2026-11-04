# Cerberus — routing, protected access and provider VPN policy

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)


## Read Cerberus by responsibility

[Connections](connections.md) · [VPN script walkthrough](../reference/automation.md#proton-profile-switching) · [Policy decisions](../decisions/README.md#routing-and-provider-vpn) · [Updates](system-updates.md) · [Security evidence](security.md)

| Question | Start here | Related dependency |
|---|---|---|
| Where does traffic go? | [Connection register](connections.md), [network boundaries](../showcase/architecture.md#3-network-responsibilities-and-boundaries) | RelayX switches same-VLAN data; Cerberus owns routed policy |
| What changes when I switch Proton? | [Transaction and actual worker functions](../reference/automation.md#proton-profile-switching) | Profile store, controller hold, media acknowledgements, constrained receiver and rollback |
| Why can normal Internet fall back while downloads stop? | [Routing decision](../decisions/README.md#routing-and-provider-vpn) | Management availability and acquisition privacy are distinct requirements |
| What does the website exception change? | [DNS refresh implementation](../../automation/proton-activation/wifi_dns_refresh.py), [scope and limits](#exceptions-and-their-limits) | Interface, rule order, alias lifetime and existing client states |
| What should be checked before a rule change? | [Maintenance](#maintenance-and-recovery), [connections](connections.md) | Aliases, state, gateway, actual client entry interface, DNS and protected WG1 access |
| What is evidence that logging works? | [Source-to-index delivery](security.md#detection-path-proof) | A sender setting alone does not establish receiver/index arrival |

The architecture records an i7-8550U with eight visible logical CPUs and about 32 GiB memory; the appliance platform is OPNsense. Hardware and version evidence retain their original dates in the [platform record](../../implementations/privilege-module-audit/enterprise-platforms.json). A complete sanitized native interface/rule/alias rebuild template is still required for whole-appliance reconstruction; the VPN source is a constrained integration, not a replacement firewall configuration.

## What it provides

Cerberus runs OPNsense and is the routing/firewall authority. It separates management, infrastructure services, Wi-Fi clients and exercise environments according to the configured interfaces and rules. Enterprise, Range, Sandbox and DMZ labels in Phoenix describe operational roles; labels alone do not prove firewall isolation.

The protected administrative path is the operator's Wi-Fi/remote connection through the management WireGuard tunnel into the management network. Changes must preserve that path and its dependencies. Traffic between machines on the same Layer-2 segment does not necessarily traverse Cerberus and cannot be made visible by inventing a firewall label.

## Different VPN purposes

| Function | Purpose | Failure behavior / boundary |
|---|---|---|
| Management WireGuard | Operator access to management systems | Protected during provider-profile changes |
| Home-client WireGuard | Selected client access and routing | Its traffic enters through its tunnel interface, not the Wi-Fi interface |
| Range/Sandbox tester assignment | Intended participant access to exercise networks | Native assignment observed; end-to-end participant access and role design are not fully accepted |
| Proton provider tunnel | Outbound privacy routing | General Internet fallback and media-acquisition holds are separate policies |

A provider VPN is not required for ordinary Plex library sharing. It serves a different purpose from a remote-access tunnel. Routing every traffic class identically would erase important differences between management availability and acquisition privacy.

## Profile activation workflow

1. An authorized operator uploads a provider configuration into protected storage and chooses a saved profile.
2. The browser submits an identifier, not provider key material, to a guarded action queue.
3. A controller worker places media acquisition on hold and waits for gate acknowledgements.
4. A constrained receiver on Cerberus changes only the pinned provider peer fields and arms rollback.
5. Handshake freshness, tunnel-bound probes and protected configuration are checked.
6. Success releases the hold; a failed check restores the prior profile. Ambiguous failures remain held for review.

The original profile is saved as a return option. Uploading is not activation. A live user-selected switch was accepted after false-negative checks were corrected. Learned peer ordering/roaming data is not confused with configured key and allowed-network invariants. Gateway delay alone is not treated as complete failure when the bounded tunnel probe and handshake succeed. Loss/down/probe failure remains non-permissive.

## Direct implementation map

| Capability | Source, decisions and acceptance |
|---|---|
| Profile intake and location metadata | [Profile location implementation](../../automation/proton-location/README.md) |
| Guarded activation, rollback and protected paths | [Activation source and verification](../../automation/proton-activation/README.md) |
| Visible switching feedback | [Operator feedback](../../automation/proton-activation/SWITCH-FEEDBACK.md) |
| Monitoring follows the selected endpoint | [Monit and path-state integration](../../automation/proton-monitoring/README.md) |
| Tunnel exit observation | [Exit-display implementation](../../automation/proton-exit-display/README.md) |
| Isolated failure tests | [Recovery acceptance and limits](../../automation/proton-activation/RECOVERY-VALIDATION.md) |
| Scoped website exceptions | [Exception design](../../assessments/arrakis-encryption-migration/WEBSITE-EXCEPTIONS.md) |

## Exceptions and their limits

The HTTPS exception mechanism is interface-scoped and ordered ahead of the Wi-Fi provider policy. A bounded scheduled resolver tracks approved hostnames, admits public IPv4 answers, expires old entries and caps table size. This is an IP-based CDN exception, not hostname-aware decryption of HTTPS. Shared addresses, alternate DNS and IPv6 require explicit consideration. A device tunneling through WireGuard does not match a rule merely because its physical connection is Wi-Fi.

## Maintenance and recovery

Use native OPNsense configuration and service mechanisms; retain protected checkpoints inside the lab. Rule review includes aliases, interface, order, route/gateway selection, existing states, affected consumers and validation from the actual client path. A successful management-side connection does not prove remote VPN acceptance.

The project records firmware/crash investigation and repairs, but does not claim an appliance can never crash. Timed rollback and reboot recovery need their own acceptance evidence. Cerberus OS updates are deliberately not unattended. Public documentation contains no provider endpoint, WAN/VPN address, key or raw firewall export.

## 18 October 2026 — Custom dashboard removed

Owner requested removal. Removed os-daemon-dashboard 2.0.0 and the selector widgets from two user layouts, retaining standard OPNsense dashboard content. No custom landing pages remained. Native package checksum and PF syntax checks passed; fresh SSH access and a recent WG1 handshake were observed. The standard dashboard route returned HTTP 200 with authentication required; this is a route/authentication-boundary check, not a logged-in visual acceptance test.

Archived the exact 980-byte PHP report locally with protected permissions before clearing it. The reviewed entries concerned command-line PHP execution, including parse failures and an unavailable token_get_all function. No kernel dump was found. The PHP report remained empty after verification. This does not establish that future appliance failures cannot occur.

No firewall reload, route change, service restart or reboot. Historical source/packages remain recovery artifacts, not an active deployment or authorization to reinstall the removed dashboard.

## Native Monit ordering — 18 October 2026

Reordered existing native service definitions: Forge, Arrakis, Caladan, RelayX and Cerberus SSH; then Phoenix; then Argus, MON and LOG; then DNS, Issuing CA and remaining program/resource checks. This groups existing system-level checks without inventing new coverage or removing resource checks. The native status XML consumed by the standard widget confirmed this order after a Monit reload. The dashboard JavaScript was not patched. A protected configuration checkpoint was retained, and the PHP error report remained empty.

Related: [Infrastructure index](README.md) · [Switching boundaries](relayx.md) · [Logging and PKI](security.md)

## Website exception update — 1 November 2026

[Current worker, scoped policy reference, guarded hostname command, rollback and dated acceptance](../../implementations/networking/website-exceptions/README.md) capture the Wi-Fi-only HTTPS ISP exception. Approved websites and their login destinations share the same destination table; actual identities remain protected local inputs. No firewall configuration, WireGuard management, NAT or media VPN policy changed. The existing minute refresh naturally repopulates the bounded destination table. This is routing acceptance, not an account-login test.

## Registered health transport — November 4

The old aggregate Ansible root login is superseded by [restricted native appliance acceptance](../../implementations/monitoring/host-liveness/README.md): fresh matching observer identity plus four exact core Monit checks. Six Linux peers use strict pinned SSH and the controller checks its local runtime; the existing eight-host compatibility cohort passes without broader Cerberus authorization. The guardian's twenty-second contract can refresh only read-only evidence, respects the existing owner/maintenance hold and retains fresh host failures as attention. Independent MON confirms the actual results. This does not replace firewall policy checks, indexed log-delivery acceptance or complete receiver/appliance rebuilding.

## Native observer rebuild inputs — November 4

[Recovered receiver source and command-level reconstruction](../../implementations/monitoring/cerberus-observer/README.md) now capture the installed fixed PHP program with twelve explicit local bindings, strict renderer, original minute owner units, authorization shape, actual source/syntax/forced-command acceptance and rollback/stop limits. It supplies native LLDP/Monit/Wake inventory, local Wazuh counters, WAN counters, provider path/location/exit and two-rule/seven-route evidence. Existing restricted key authority and native freshness were checked without a production change. Output is trusted local administration data; complete new-appliance persistent user/policy/plugin/helper bootstrap remains separate.

## Native command bounds — November 4

[Bounded observer source and native acceptance](../../implementations/monitoring/cerberus-observer/README.md) supersede the original unbounded execution helper. The same fixed observer now limits native commands/output, terminates their process groups and makes incomplete evidence unavailable. The exact tested source was atomically placed with a protected rollback checkpoint; existing fixed-key restrictions, OPNsense configuration, routing/VPN/firewall policies and minute schedule are unchanged. Ten isolated finite cases, a normal candidate and later scheduled consumer/four core checks pass. No whole-PHP/filesystem or complete-appliance rebuild claim follows from this boundary.
