# LOG — source-attributed logging

[Home](../../README.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

LOG receives and forwards Enterprise logs while preserving original source identity. [Argus](argus.md) supplies Security Onion indexing; [Wazuh](wazuh.md) supplies an independent host-assessment path. [PKI](pki.md) supplies service identity and trust.

## Platform and placement

The dated guest inventory records DAEMON-LOG-01 on Forge-01, Debian 13, 2 vCPU and 2 GiB memory. [Resource/OS evidence](../../implementations/proxmox/rebuild-inventory/GUESTS.md). A local boot disk reduces NAS boot dependency, but native configuration, queues, certificates, clock and receiver/index availability still matter.

## Transport and consumers

Enterprise syslog uses authenticated TLS with source identity and exact server-name checks. RelayX uses attributed CEF over TLS to a source-restricted LOG receiver, then the established Enterprise forwarding path. Local parser hops are explicitly distinguished from network transport. Cerberus and NAS logging integrations have their own source evidence; one sender's accepted receipt does not establish another's delivery.

The original enterprise TLS acceptance found nine unique test events, each indexed once; negative tests rejected absent/unauthorized client identity, wrong server names and plaintext paths. RelayX and later Caladan integration have separate evidence. [Shared service record](security.md#shared-enterprise-services).

## What the automation proves

[Delivery-proof workers](../../implementations/enterprise-delivery-proof/README.md) generate identity-bound recurring markers and correlate indexed results. [Audit delivery](../../implementations/enterprise-audit-delivery/README.md) and [audit pipeline](../../implementations/enterprise-security-pipeline/README.md) trace host audit through collection and index. Markers are bounded tests; they do not prove every intended file, parser, retention policy or event type is healthy.

Sender configuration, open TCP listener, TLS handshake, receiver acceptance, parser attribution and indexed arrival are distinct checkpoints. A forwarded copy through LOG must not be counted as independent corroboration of the original event. Phoenix [coverage freshness](../reference/automation.md#coverage-freshness) supervises the evidence's age separately.

## Operations and failure behavior

```sh
systemctl is-active rsyslog
systemctl status daemon-coverage-guard.timer --no-pager
```

Use native validation and the component's expected service names on the installed baseline. Check certificate expiry/name/chain, queue pressure, source restrictions and current indexed receipt before changing routing or assuming data loss. Do not empty queues, disable TLS validation or replace source attribution merely to clear an alert. Preserve logs through dependent maintenance where possible.

A separate isolated LOG restore accepted OS boot from Caladan storage. It does not establish all live receivers or end-to-end application recovery. [Dated recovery receipt](../../evidence/recovery-and-media-20261015.json). Complete sanitized receiver/parser configuration and fresh restoration acceptance are required for a rebuild; credentials and private key material remain protected.
