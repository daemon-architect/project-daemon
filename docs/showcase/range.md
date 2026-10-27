# The Range — applications, identity, attack simulation and recovery

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

The Range is a collection of purpose-built workloads and learning workflows, not a BSD-only experiment. It combines Windows identity and workstation roles, Linux applications and databases, intentionally vulnerable Sandbox targets, Kali, BSD service foundations, lab Wazuh, traffic simulation and guarded Phoenix tooling. The 24 October hypervisor inventory confirms the guests and network attachments listed below. They were stopped at collection; no guest was started to make this guide look active.

## Actual placement and responsibilities

```mermaid
flowchart TB
    P[Phoenix administrator workflows] --> EX[Ten-category OWASP fixture pilot]
    P --> TOOL[Environment-scoped network tools]
    P --> REC[Baseline and recovery controls]
    subgraph R[Range — VLAN 60]
      DC[DC-01 / DC-02 identity roles]
      W[Two Windows workstation roles / Linux workstation]
      S[Application / database / file server roles]
      BSD[OpenBSD / FreeBSD]
      SN[Range sensor / held scanner]
    end
    subgraph B[Sandbox — VLAN 160]
      J[Juice Shop / Metasploitable]
      L[Two Linux Sandbox guests / RED01]
      WM[Lab Wazuh]
    end
    K[Kali — attached to both 60 and 160] --- R
    K --- B
    EX --> S
    EX -->|Explicit event relay| WM
    TOOL -. Authorized target selection .-> R
    REC -. Separate from fixture reset .-> R
    D[DMZ WEB01 — VLAN 70]
```

This is a placement/workflow diagram, not proof that every arrow is permitted by current firewall policy. Kali's two attachments and the Range controller's management attachment are explicit trust boundaries requiring their own path tests.

| Systems observed on Forge | Purpose / placement | Evidence boundary |
|---|---|---|
| RANGE-DC-01, RANGE-DC-02 | Windows identity/domain and DNS roles; VLAN 60 | Named role and configured attachment confirmed; domain replication was not tested in this review |
| RANGE-WKS001, RANGE-WKS002, RANGE-LNX001 | Windows and Linux workstation roles; VLAN 60 | Existing guests, not a claim of active user sessions or current OS patch state |
| RANGE-SRV-APP01, RANGE-SRV-DB01, RANGE-SRV-FILE01 | Application, database and file-service roles; VLAN 60 | APP hosts the accepted OWASP fixture pilot; other live services require powered-on acceptance |
| KALI | Assessment workstation; VLAN 60 and 160 | Both attachments confirmed; not proof of forwarding or unlimited inter-environment permission |
| RANGE-SBX-JUICE01, RANGE-SBX-META01 | Deliberately vulnerable Juice Shop and Metasploitable targets; VLAN 160 | Preserve intended vulnerable baselines; not ordinary unattended patch targets |
| RANGE-SBX-LNX01, RANGE-SBX-LNX02, RANGE-RED01 | Sandbox Linux and red-team roles; VLAN 160 | Resource inventory does not establish installed tools or scenario acceptance |
| RANGE-LAB-WAZUH01 | Separate exercise logging/detection system; VLAN 160 | OWASP relay delivery has dated acceptance; separate from Enterprise Wazuh |
| RANGE-SENSOR01, RANGE-SRV-SCAN01 | Range sensor and legacy scanner roles; VLAN 60 | Provisioning is not sensor coverage. Greenbone remains held pending artifact/feed remediation |
| RANGE-SRV-OPENBSD01, RANGE-SRV-FREEBSD01 | PF/proxy/TLS, ZFS and jail foundations; VLAN 60 | Accepted foundations described below; full networked application exercises unfinished |
| RANGE-DMZ-WEB01 | DMZ web role; VLAN 70 | Kept distinct from Range/Sandbox membership |
| RANGE-CTL-01 | Range control role; currently attached to VLAN 80 | Name does not establish isolated placement; management attachment explicitly recorded |
| RANGE-TPL-DEBIAN13, RANGE-TPL-WINSERVER, RANGE-TPL-WIN11 | Template sources | Not running training services; template attachments are not active workloads |

[Current resource and attachment receipt](../../evidence/2026-10-24-topology/range-inventory.json). Offline OS names above are role descriptions, not a fresh guest-OS interrogation.

## A complete exercise loop that has actually been implemented

1. Authenticate to Phoenix and open **Operations → Range exercises**.
2. Select a scenario and create a bounded session. The fixture begins in its vulnerable state.
3. Submit the legitimate control case, then investigate the abuse case with progressive hints.
4. Inspect the timeline and run explicit positive/negative behavior checks.
5. Apply the predefined teaching fix and verify that legitimate behavior still works while the abuse case is rejected.
6. For the logging scenario, refresh lab Wazuh evidence and distinguish individual alerts from relay correlation.
7. Reset only the session or stop it. Session expiry is two hours; it does not power down the VM or restore a disk snapshot.

| Exercise family | What the learner can demonstrate |
|---|---|
| Access control / injection | Cross-owner access denial; parameterized search preserves normal results |
| Misconfiguration / software supply chain | Debug disclosure removed; altered package bytes rejected by a pinned digest simulation |
| Cryptographic disclosure / insecure design | Synthetic private export protected; an order cannot drive inventory negative |
| Authentication / integrity | Revoked session rejected; modified HMAC message rejected |
| Logging / exceptional conditions | Three fresh failures produce labeled evidence; failed dependency cannot leave a partial ledger update |

All ten fixture categories have lifecycle acceptance. These are synthetic teaching examples, not exhaustive OWASP coverage or a remotely exposed vulnerable web estate. The target binds loopback; the pilot reaches fixed fixture operations through the existing guest-agent control path. No uploaded package is executed. The UI applies predefined fixes rather than allowing source editing.

**Go directly to the implementation:** [fixture engine, API, tests and runbook](../../automation/range-exercises/README.md) · [live lifecycle results](../../evidence/range-exercises/live-verification.json) · [browser results](../../evidence/range-exercises/ui-verification.json) · [lab Wazuh relay result](../../evidence/range-exercises/wazuh-relay-verification.json).

## Detection, simulation and scanning are separate capabilities

**Lab detection.** The logging exercise emits synthetic events through an explicitly identified relay. Individual Wazuh rule 100420 and relay-correlation rule 100422 passed the fresh three-event test. Native frequency rule 100421 did not consistently trigger for three events; its separate six-event result is not substituted for that failed acceptance. Enterprise Fleet and Enterprise Wazuh are not the exercise detection back end.

**Traffic simulation.** The [recovered deployed API/controller](../../implementations/traffic-simulator-recovered/README.md) establishes seven profiles, three intensities, duration/business-hour controls, GHOSTS HTTP activity and separate SMB2/PostgreSQL negotiation. Source and timer metadata were inspected without running simulation. Guest provisioning and new isolated ground-truth acceptance remain incomplete.

**Network tools.** Phoenix provides environment selection, explicit targets, fixed Nmap profiles, bounded execution, history with the actual command and per-job Stop. Discovery, common TCP services and three reviewed NSE vulnerability checks have published source/tests. This is not an unrestricted shell or automatic exploitation. Existing live acceptance was against the controller; it does not prove a clean full Range scan. Sandbox execution remains held pending an isolated origin. [Source, workflow and exact limits](../../automation/scanner-environments/README.md).

## BSD is one branch of the curriculum

OpenBSD has accepted native TLS proxy and scoped port-access checks. FreeBSD has a separate ZFS exercise pool and a disposable snapshot/restore acceptance. Its three jail roots — web, application and database — have staged bases and tested isolated start/stop, with networking/raw sockets/mounts disabled and autostart off. Service packages have a separate dated receipt. These do not establish a functioning networked three-tier application.

[BSD design](../architecture/range-bsd.md) · [phase-one commands and acceptance](../runbooks/bsd-range-phase-one.md) · [jail construction and limits](../runbooks/range-jail-foundations.md) · [jail receipt](../../evidence/range-jail-foundations.json) · [service-package receipt](../../evidence/range-service-packages.json).

## Reset means three different things

| Mechanism | What it restores | What it does not prove |
|---|---|---|
| OWASP session reset | Only the session's vulnerable fixture state, preserving its timeline | Whole-VM rollback or infrastructure recovery |
| BSD disposable snapshot | A specific tested exercise dataset | Every jail, OS disk or external dependency |
| VM baseline/backup restore | Selected guest image under identity/isolation gates | Automatic recovery of shared datasets or the entire lab |

[Restore isolation and command-level acceptance](../../implementations/enterprise-runtime-acceptance/RESTORE-RUNBOOK.md) documents the distinction. Its new generic verifier is unit-tested; fresh isolated acceptance using that wrapper remains pending.

## What remains before calling this a complete cyber-range

Bounded network-facing Kali exercise access, actual segmentation tests, pinned Juice Shop curriculum integration, delegated learner identities, per-environment authorization, power-on preflight, source-edit/retest workflows, complete simulator publication, dedicated scan origins and full scenario-to-baseline recovery acceptance remain open. Stopped guests are not failures, but they are not live demonstrations either.

## Recovered simulator controller

[Actual deployed API/controller, profiles, schedules and failure behavior](../../implementations/traffic-simulator-recovered/README.md) are now published with provenance. Guest provisioning and new isolated ground-truth acceptance remain separate. The monitor enforces policy and must not be executed as a read-only probe.

Related: [Project home](../../README.md) · [Architecture and evidence](architecture.md) · [Evidence map](evidence-map.md)
