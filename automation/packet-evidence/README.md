# Bounded retained-packet evidence reader

System context: [argus](../../docs/infrastructure/argus.md) · [phoenix](../../docs/infrastructure/phoenix.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

[Project home](../../README.md) · [Security workbench](../../docs/showcase/security-workbench.md)

This is an explicitly sanitized reference extraction of the deployed Security Onion retained-PCAP reader. The extraction, tuple matching and input validation functions are preserved; the capture root and approved network scopes are replaced with example values. Remote Fleet/index queries and credentials are omitted. This is not a production deployment script.

## What the reader does

- Validates a fixed request schema and a five-minute maximum window within seven days.
- Requires at least one endpoint in the example approved scope.
- Matches bidirectional IPv4 tuples, optional TCP/UDP ports and up to two VLAN tags.
- Handles supported classic-PCAP byte orders and timestamp resolutions.
- Bounds input files, input volume, time, packet count and output size.
- Skips malformed or partial rotating records and reports partial results explicitly.
- Produces a checksum and a bounded in-memory result. No raw capture is committed here.

The wider deployed workbench provides authentication, request ownership, export expiry and audit records; those controls are outside this reference module. The parser is not a general protocol dissector and does not decrypt TLS or support every capture format.

## Offline reproduction

```bash
python3 -m unittest discover -s tests/packet-evidence -p 'test_*.py'
```

The tests generate tiny synthetic Ethernet/IPv4 packets in temporary directories. They cover schema/scope rejection, invalid windows, VLAN/plain packets, both byte orders, bidirectional matching and port filters. They do not query infrastructure, start captures or read real traffic.
