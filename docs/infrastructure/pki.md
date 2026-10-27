# PKI — Root CA, issuing CA and certificate consumers

[Home](../../README.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Internal certificates establish service identity. Their names, trust chain, renewal owner, installed key and actual served certificate must agree. A port responding over HTTPS is insufficient acceptance. [LOG](log.md), [Forge](forge.md), [Phoenix](phoenix.md) and media depend on this trust.

## Authority and placement

The offline Root CA anchors the hierarchy and is operated deliberately. The issuing CA is a separate Enterprise guest; the dated inventory records DAEMON-CA-ISSUING on Forge-01 with Debian 13, 2 vCPU and 2 GiB memory. [Guest evidence](../../implementations/proxmox/rebuild-inventory/GUESTS.md), [service roles](security.md#shared-enterprise-services). Root/signing keys and recovery material are excluded from Git.

## Certificate lifecycle

| Stage | Required evidence | Example implementation |
|---|---|---|
| Issue / enroll | Authorized service identity and correct names | [Forge-02 enrollment](../runbooks/forge-02-enterprise-enrollment.md) |
| Renew | Approved existing service credential and intended issuer | [Host mTLS renewer source](../../implementations/proxmox/forge02/renew-proxmox-cert.py) |
| Validate before install | Chain, public-key match, subject and SAN | Same renewer; CA signing credential does not reside on hypervisor |
| Apply | Install only to intended application; retain prior certificate | Enrollment runbook's service-specific acceptance/rollback |
| Verify consumer | Actual served fingerprint, hostname, chain and listener readiness | [Bounded served-certificate helper and tests](../../implementations/monitoring/unattended-workflows/README.md#other-repaired-dependencies) |
| Observe expiry/failure | Native timer and dated result, not just enabled status | [Operations register](operations.md) |

The Plex renewal repair waits within a bounded deadline for the served fingerprint and active listener. It preserves active-session deferral, certificate validation and rollback. This fixed a readiness race; it does not publish the complete Plex certificate deployment worker.

## Operating principles and reconstruction

Private keys stay with their intended service/protected recovery store. A client must trust the internal root to validate internal service certificates. Public Plex sharing and internal CA trust are different access paths. Do not distribute a CA private key as a client trust file, bypass hostname checks, or copy another system's service identity.

Before a CA or application change, trace every renewal timer, mTLS client, trust store, DNS name and service reload consumer. Afterward verify the certificate that is actually served from the client's path. A successful local issuance request is not proof an iPhone or remote browser trusts the deployed endpoint.

Rebuild requires protected root/issuer recovery material, authority configuration, policy and service-specific renewal inputs. The repository provides representative deployed renewal code and targeted checks, not a complete independently tested PKI bootstrap. Existing password-authentication policy is unchanged. [Rebuild requirements](../REBUILD-CONTRACT.md), [Status](../CURRENT-STATUS.md).
