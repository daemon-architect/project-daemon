# Tests and verification

[Project home](../README.md)

Run the published IOC tests without network or lab access:

```bash
python3 -m unittest discover -s tests/investigations -p 'test_*.py'
python3 -m unittest discover -s tests/packet-evidence -p 'test_*.py'
python3 -m unittest discover -s automation/media-checkpoints -p 'test_*.py'
```

The five tests verify bounded structured queries, rejection of invalid addresses, inconclusive empty results, alert/verdict limits, and playbook selection. They use synthetic documentation addresses.

[Recorded live-browser acceptance](../evidence/phoenix-ioc-browser-2026-10-15.json) covers authenticated case access, anonymous denial, visible evidence and responsive layouts. A saved receipt is evidence of that run, not a continuously passing test.

No production credentials, active scans, reset operations or network targets are needed to run the offline suite.

The packet-evidence suite adds two test methods covering multiple PCAP formats, bidirectional/port matching, VLANs and invalid scopes. Seven test methods pass across the two suites.

The media suite adds eight checkpoint regression tests. Fifteen test methods now cover the three published implementations. See the [media source notes](../automation/media-checkpoints/README.md) for the destructive production behavior that the offline tests do not invoke.
