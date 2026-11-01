# Keep the inventory reader in encrypted host recovery inputs

The fixed reader is an operational dependency. An archive containing only `/usr/local/sbin` would omit its `/usr/local/libexec` implementation. Coverage schema v3 includes that directory and validates the declared reader's exact SHA-256, root ownership, regular-file type and nonwritable mode. Missing, changed or unsafe readers fail verification. Older v2 archives remain inspectable historical integrity evidence and do not claim current reader coverage.

Included source is the actual encrypted hypervisor exporter, controller client, shared planner/validator and native schedule. The exporter builds a protected temporary archive on the hypervisor, encrypts it to the controller's supplied recipient certificate, and streams only ciphertext. The controller decrypts into a root-only temporary directory, inspects the archive without extracting it, validates coverage, retains five ciphertext copies and publishes a bounded receipt. It does not claim a tested bare-metal restore. Archives contain protected operational material and must stay inside the lab; this repository contains no backup archive or recipient key.

## Rebuild and activation

Prerequisites: Python 3, OpenSSL CMS, GNU tar, OpenSSH, root-only recipient key/certificate on the controller, recipient public certificate on Forge, pinned SSH host identity and a separate source-restricted forced-exporter key. Supply those protected inputs separately; the private recipient key must have a recovery copy through the established protected backup process. The fixed exporter command grants archive read access and therefore requires a separate identity from the inventory reader. Never authorize this exporter with the inventory key.

On **both hosts**, install the reviewed library before the client/exporter:

```sh
install -d -m 0755 /usr/local/lib/daemon
install -m 0644 config_archive_coverage.py /usr/local/lib/daemon/config_archive_coverage.py
```

On **Forge**, install the exporter and root-owned recipient certificate through the existing protected provisioning path:

```sh
install -m 0755 daemon-forge01-config-export /usr/local/sbin/daemon-forge01-config-export
install -d -m 0700 /etc/daemon/forge01-config-backup
install -m 0600 /root/protected-provision/recipient.crt /etc/daemon/forge01-config-backup/recipient.crt
```

Authorize the separate backup public key with `restrict`, the controller's exact source address and the fixed command `/usr/local/sbin/daemon-forge01-config-export`; preserve other keys. Store the corresponding key, trusted known-hosts, `recipient.crt` and `recipient.key` under `/opt/daemon/secrets/forge01-backup`, root-only. Use the separately supplied private site addressing: the captured client source currently targets the internal Forge address shown in its fixed SSH command. Review and replace that target for another installation; never broaden the remote command.

On **the controller**:

```sh
install -m 0755 daemon-forge01-config-backup /usr/local/sbin/daemon-forge01-config-backup
install -m 0644 daemon-forge01-config-backup.service daemon-forge01-config-backup.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/daemon-forge01-config-backup.{service,timer}
systemctl daemon-reload
systemctl start daemon-forge01-config-backup.service
systemctl show daemon-forge01-config-backup.service -p Result -p ExecMainStatus
systemctl enable --now daemon-forge01-config-backup.timer
python3 -m unittest discover -s . -p test_coverage.py -v
```

Read only allowlisted receipt booleans when sharing verification. Require success, encryption, decrypt, integrity, v3/current coverage, fixed-reader coverage and five retained copies. [The actual native job passed](verification-20261101.json); this does not prove a full host restore. The matching model helper is included under `providers/model/payload/usr/local/lib/daemon/` and must be upgraded with the producer so the dashboard does not accept legacy coverage as new proof.

## Failure and rollback

Do not delete the last valid ciphertext on a failed backup. Restore checkpointed planner, client/exporter, model helper and native units together; reload units and rerun the actual encrypted job. Preserve old receipts with their original schema, timestamps and limits. A v2 receipt may still pass archive integrity but the current model correctly leaves reader coverage unknown. Never extract a host archive into a live root filesystem as an acceptance test.
