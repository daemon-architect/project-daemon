# Engineering decisions and tradeoffs

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

## A command center built around evidence

Phoenix combines application state, infrastructure observations and security records. The browser consumes cached, bounded models; it does not SSH into machines on every page request. Detail views fetch additional evidence when the operator selects an object.

This keeps page responsiveness separate from a slow collector. Each source carries observation time and availability. Stale data is useful historical evidence, but must not silently become a healthy present-tense result.

**Recorded outcome:** the initial environment-model acceptance measured millisecond-scale cached builds and small payloads. Those measurements describe the tested build, not a universal performance SLA. Later browser checks cover desktop and mobile layout, interaction and JavaScript errors.

## A web session should not become unrestricted root

The project progressed from a tightly constrained API process to a dedicated web identity. Request publication and operation execution are separate responsibilities. The privileged worker owns completed results; the web account cannot overwrite them or edit its own application code.

Console and terminal brokers require distinct service credentials; loopback location alone is not their authentication. Separately, the main API explicitly permits selected plaintext loopback reads without a browser session. That exception excludes console API prefixes and all mutations. [Exact recovered access decisions and tests](../../implementations/phoenix-access-recovery/README.md). Browser sessions still authorize access to the permitted capabilities, so a stolen authorized session remains a serious risk.

**Tradeoff:** useful administration requires controlled authority. The design narrows and records it rather than pretending a dashboard can have no privileges.

## Correlation needs a reason

Shared addresses and matching timestamps are useful starting points but weak proof. The case model records why an observation was associated: community ID, five-tuple/time proximity, or same-client DNS resolution of the destination.

Forwarded log copies may look like multiple sources while describing the same event. Alert severity, reputation and a malware signature are not independently sufficient to declare execution or compromise. Automated results explicitly distinguish unavailable evidence, bounded observations and review requirements.

**Example:** signatures in transferred reports or storage content can produce genuine signature matches without demonstrating that the named malware executed. Those cases require payload/context investigation and endpoint evidence; blanket dismissal or blanket isolation would both be poor engineering.

## Automation must stop safely

Jobs use timeouts, locks, bounded queues and explicit completion records. Retries preserve useful state. Failed collection does not erase prior evidence or imply safety. Recurring tasks execute under timers rather than depending on an assistant to issue commands repeatedly.

The IOC worker performs read-only historical queries and stores evidence receipts. It does not execute instructions from logs, run downloaded samples, or automatically turn an external IP into a firewall block.

**Tradeoff:** constrained collection may be incomplete. The interface shows that limitation rather than inventing certainty.

## Protect management while changing the network

The operator's management access path is a production dependency. Network changes must preserve it, separate Enterprise from exercise environments, and distinguish deliberate exceptions from general reachability.

Positive and negative path checks provide useful evidence. A timeout alone does not prove which firewall rule blocked traffic; later indexed firewall/route context improves attribution. Source namespace, IPv6 coverage and test time remain part of the result's scope.

## A backup is a candidate for recovery

Restore tests create isolated copies, strip network interfaces, check ownership, boot selected services and clean up their own resources. This avoids duplicate identities appearing on production networks during a test.

The result applies to the tested backup and checked services. It does not automatically verify external storage, application logins, every historical backup, or coordinated recovery after losing several physical systems.

**Constraint:** the home lab has no UPS and no independent offline backup destination. Storage replicas improve resilience but do not eliminate shared-site failure risk.

## Storage identity is not always content identity

A media worker became stuck because normalized destination metadata changed ctime after copying. Treating every identity mismatch as a failed copy caused repeated work and prevented progress.

The correction uses content hashing and pre/post stability checks when metadata changes. Validated copy progress is checkpointed, mutation invalidates reuse, and budget expiration defers work instead of deleting valid data. Cleanup acts only after delivery evidence supports reclamation.

**Recorded outcome:** one 45-file job completed and reclaimed 23.47 GB from staging; library copies were retained. This proves that repair path, not that the entire backlog disappeared.

## Encryption requires identity verification

The Enterprise syslog migration uses internal PKI, host-local private keys, mutual TLS and permitted peer identities. Renewal jobs validate returned certificates and preserve recovery paths around service reloads.

A local parser handoff on the sensor is distinguished from a network plaintext hop. Scope matters: the recorded migration's tests cover named sources, and later additions require their own acceptance evidence.

## LACP is aggregate throughput, not magic bandwidth

Caladan's observed configuration uses four negotiated 1 Gb members through RelayX. Multiple flows can distribute across members, but a single ordinary flow remains limited by a member's speed. The removed 10 Gb card is not displayed as active.

Phoenix labels logical storage dependencies separately from physical link status. A dotted path describes a relationship; it is not evidence of a failed cable.

## Deliberately small application footprint

Phoenix uses standard-library Python collectors and browser modules where practical, reuses existing source collection and loads workspace details on demand. Separate infrastructure platforms retain their own responsibilities rather than being duplicated behind a new dashboard.

**Tradeoff:** custom integration requires tests, freshness handling, clear failures and maintainable interfaces. Reducing dependencies does not remove those engineering obligations.

## AI-assisted work versus runtime AI

AI tools assisted implementation, troubleshooting and documentation. The described IOC worker performs deterministic queries and rule-based assessments. There is no claim here that a language model independently hunts, proves compromise or safely contains attackers at runtime.

Related: [Project home](../../README.md) · [Capabilities](capabilities.md) · [Delivery record](../archive/delivery-record.md)
