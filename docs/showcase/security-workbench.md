# Security visibility and packet evidence

[Project home](../../README.md) · [Case studies](case-studies.md)

![Enterprise Security Onion visibility](../screenshots/phoenix-soc-coverage.png)

Phoenix's Security Onion workbench separates three questions:

1. Is a system represented in the Enterprise inventory?
2. Does it have a matching online Fleet registration?
3. Is there recent host-log or network evidence for it?

Those are different measurements. A router or switch can provide logs and observed traffic without a Fleet agent. An offline registration does not automatically mean a running Enterprise workload lost coverage. Counts are interactive so the operator can inspect contributing systems rather than infer meaning from a number alone.

The screenshot is a genuine capture of `/soc/`. It reports the collected state at that time; it is not a promise that all Enterprise machines have agents or that every source is complete.

## Investigation and evidence workflow

The workbench exposes investigation context and a bounded retained-packet export workflow. Export requests specify a source, destination, time window and optional protocol/port. The server validates scope and request shape; an independent worker reads retained capture files and produces an expiring result.

The recorded implementation limits export windows to five minutes, output to 20 MiB or 20,000 packets, and retained-file scanning by time/volume. Unsupported or rotating partial records are reported rather than silently treated as a complete conversation. Completed exports expire after fifteen minutes. These are application limits, not assurances that the sensor captured every packet.

The included [reference reader](../../automation/packet-evidence/packet_reader.py) and [offline tests](../../tests/packet-evidence/test_packets.py) let a reviewer inspect these mechanics without accessing the lab.

## Local CyberChef

A local CyberChef bundle is accessible from the workbench for byte, encoding, extraction and hash analysis. The recorded deployment uses dark mode, disables URL input persistence and restricts network recipes through browser policy. CyberChef is not a Wireshark replacement and does not decrypt captured TLS traffic.

A prior acceptance test exported a retained two-second conversation and verified its checksum. The result was correctly marked partial; no packet payload is included in this repository. That historical test is documented in private implementation receipts awaiting curated publication, not newly executed for this showcase.

[Recorded UI/CyberChef acceptance receipt](../../evidence/security-workbench-browser-2026-10-15.json) confirms the tested timeline, local asset and network-recipe policy checks; it is not a fresh packet-capture test.

## Current analytical boundaries

- Network capture loss remains a known limitation.
- Fleet status, host-log evidence and observed network traffic must not be collapsed into one universal “covered” status.
- The separate IOC worker automates bounded historical evidence gathering; historical Wazuh queries are still pending.
- Shared addresses, stored-content signatures and duplicate forwarding require careful interpretation.
- No active scan, PCAP export, console session, reset or VM power action was executed to capture this gallery.
