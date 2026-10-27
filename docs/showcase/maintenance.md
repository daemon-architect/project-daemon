# Keeping the showcase trustworthy

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

## Publication acceptance

The current showcase release includes:

- A visual landing page, logical architecture diagram and navigable capability guide.
- Genuine interface captures with routes, timestamps, captions, hashes and manual review; use the gallery manifest for its current scope.
- Four engineering case studies separating evidence from interpretation.
- A delivery/provenance register covering the numbered project history and later work.
- Inspectable implementation modules with explicit deployment/reference status; use the automation index for current coverage.
- Focused offline tests and a repeatable documentation/image-integrity checker; test counts are release-specific.
- Scope and limitations: pending capabilities are not represented as completed work.

This completes the current showcase release. It does not complete the lab's engineering backlog or turn the repository into a comprehensive rebuild package.

## Update after a substantive change

1. Verify the implemented behavior and preserve a dated receipt inside the lab.
2. Update the capability or case study with the trigger, change, acceptance result and limits.
3. Capture a read-only real interface if it adds useful evidence. Do not execute operations or power on guests just for a screenshot.
4. Redact WAN/VPN addresses, secrets, API keys, accounts and personal content before export. Manually inspect text, code, image pixels and metadata. Automated pattern checks are supplemental.
5. Update screenshot captions and hashes. Preserve current versus historical status rather than silently relabeling old images.
6. Run the offline checks below. Review the exact staged diff on a topic branch, publish a PR and merge only the intended files.

```bash
python3 -m unittest discover -s tests/investigations -p 'test_*.py'
python3 -m unittest discover -s tests/packet-evidence -p 'test_*.py'
python3 tests/verify_documentation.py
git diff --check
```

No production credentials or infrastructure access are required for these checks. Do not automate publication of raw collectors, operations records or screenshots. Repository privacy is not a substitute for sanitization.

## Evidence not published in this release

Native hypervisor/storage/firewall dashboard captures, interactive console/terminal sessions and a complete source/configuration rebuild export are excluded. The current gallery shows those systems through Phoenix's actual observed views. They are not replaced with mockups. Broader publication can be added after separate access and sanitization review.

Historical Wazuh IOC collection, remaining BSD service workflows and performance/capture-loss remediation remain operational work, tracked separately from this showcase's completion.

## Documentation depth standard

A system or capability page must put its purpose, provided services, implementation sequence, source/tools, design decisions, dependency impact, operating checks, evidence dates and recovery limits together. Link it directly from the infrastructure index and relevant landing page. Do not force readers to reconstruct implementation from chronological work records. Link source and acceptance separately; label private-only or missing evidence. Update superseded claims across navigation and summary pages as well as the detailed page.

## Status reconciliation is part of publication

Update [current delivery status](../CURRENT-STATUS.md), affected landing pages, issue checklists and Project statuses before closing significant work. Link later acceptance from older phase records. Preserve original measurements and receipts; label them historical rather than letting an old pending statement look current. Verify issue and board state through the GitHub API, and run the existing documentation checks before publication.

Related: [Project home](../../README.md)
