# Project DAEMON network map

[Open the full-resolution architecture map](../screenshots/daemon-public-master.png).

[![Project DAEMON architecture: network, storage, security, operations and media dependencies](../screenshots/daemon-public-master.png)](../screenshots/daemon-public-master.png)

## Read the paths

- **Blue:** network connections through Cerberus and RelayX to compute, storage and clients.
- **Green dashed:** storage and mount relationships between Arrakis, Caladan and their consumers.
- **Orange:** application and media flow, from requests and acquisition through inspection, verified import and playback.
- **Pink dotted:** log delivery and event ingestion.
- **Cyan dotted:** metrics feeding monitoring and Phoenix.
- **Purple dashed:** trust relationships and encrypted-access paths. Encryption labels apply to the indicated path or store, not automatically to the entire environment.

The nested service blocks show placement and dependencies; they do not represent additional physical cabling. Range and Sandbox are shown separately from Enterprise services.

## Explore the implementation

| Area | Implementation and operating detail |
|---|---|
| Compute and guests | [Forge](../infrastructure/forge.md) |
| Storage and recovery dependencies | [Arrakis and Caladan](../infrastructure/storage.md) |
| Routing and trust boundaries | [Cerberus](../infrastructure/cerberus.md) |
| Switching and capture distribution | [RelayX](../infrastructure/relayx.md) |
| Operator interface | [Phoenix](../infrastructure/phoenix.md) |
| Detection, logs, metrics and PKI | [Security and observability](../infrastructure/security.md) |
| Commands, source and rebuild inputs | [Implementation index](../IMPLEMENTATION.md) |

## Provenance and limits

User-provided architecture illustration, published 21 October 2026. The image is labeled October 2026; its exact creation date is not independently established. It is a documentation snapshot, not a new inventory measurement, a health check, or proof of complete security coverage. Resource counts, placements and recovery records describe the supplied snapshot and may differ from subsequent operational changes. Use linked implementation records for dated verification and limitations.

The image was visually reviewed before publication. Embedded ancillary metadata was stripped without changing the rendered pixel data. Addresses, private DNS, credentials and provider endpoint details are not included in this published map. The original source image remains local.
