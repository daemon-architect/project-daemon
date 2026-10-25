# DAEMON: two Forge hosts and an independent quorum witness

Verified 2026-10-25. Forge-01 and Forge-02 are joined in the **DAEMON** Proxmox cluster. Both run Proxmox VE 9.2.21. Both are online; quorum reports three expected votes, three present votes and a threshold of two. No existing guest was migrated, shut down or rebooted. All eleven guests running before the join remained running. Automatic guest failover is **not enabled**.

## Placement and trust boundaries

| Component | Placement | Function and evidence |
|---|---|---|
| Forge-01 | Existing physical Proxmox host | Cluster member; existing workloads unchanged |
| Forge-02 | Dell PowerEdge R430, PERC RAID5 | Second member; no guests yet; protected controller WriteBack and physical-disk caches disabled |
| QUORUM-01 | Native TrueNAS VM `QUORUM01` on Arrakis | Independent third vote; 1 vCPU, 1 GiB RAM, 8 GiB disk, autostart enabled |
| Witness disk | Arrakis encrypted `quorum-witness` dataset | Inherited encryption; 16 GiB dataset quota; no data disk passthrough |
| Witness network | Existing Arrakis management VLAN attachment | No NAS interface reconfiguration; no NAS share access required from the VM |
| Quorum transport | Both Forge hosts to witness TCP 5403 | TLS active, client certificates sent, both clients connected |

The witness is independent of both Forge compute hosts, but still shares household power and network infrastructure. This is not geographically independent availability. Arrakis supplies storage as well as witness hosting; its outage affects those storage services independently of quorum. Running guests cannot be assumed to survive loss of their storage merely because the cluster retains quorum.

The witness uses Debian 13's official generic cloud image. Its published SHA-512 matched; ClamAV scanned the downloaded qcow2 container file clean. That scan is not a mounted-filesystem or supply-chain attestation. Signed Debian repositories supplied the installed packages. Root uses key-only access; no existing password hash or private host key was copied into its seed. Its generated SSH host key was read through the trusted TrueNAS guest agent before SSH access. The host firewall allows quorum connections only from the two Forge addresses and restricts SSH to management sources. Password and keyboard-interactive SSH authentication are disabled. Wazuh/Fleet enrollment and independent witness configuration backup remain pending and are identified as such in Phoenix.

## Preflight and ordered implementation

Use established, pinned administrative access. Review current vendor documentation and actual installed versions before repeating a cluster join. Never join a populated node to an existing cluster: the joining node inherits cluster-wide configuration.

1. Verify matching Proxmox versions, synchronized clocks, distinct hostnames, an empty joining node, and no active Proxmox tasks or existing HA resources. Test bidirectional UDP 5405 on the selected management paths. Preserve Mac/WireGuard management routing.
2. Create protected local checkpoints of `/etc/pve`, the cluster database through SQLite's backup API, SSH configuration and existing HTTPS identity. Encrypt before copying off-host; validate decryption and archive membership without restoring it. Both checkpoints passed. These are configuration backups, not guest backups or complete bare-metal recovery tests.
3. Prepare the witness on Arrakis using the native TrueNAS API. Its alphanumeric VM name is `QUORUM01`; guest hostname is `quorum-01`. Attach the existing management VLAN, a VirtIO raw disk and a public-key-only cloud-init seed. Verify cloud-init completion, SSH, nftables, qnetd and the guest agent before enabling autostart.
4. Install `corosync-qdevice` on both Forge hosts from signed repositories after a no-removal simulation. Verify pinned root SSH from Forge-02 to Forge-01 and from both members to the witness.
5. Restrict the existing `BACKUP`, `ISO` and `VM` storage definitions to Forge-01 before joining. Other existing node-only stores retain their restrictions. Local LVM remains local to each member.
6. Create the cluster on Forge-01, then join Forge-02 using the verified SSH path:

```sh
# Forge-01
pvecm create DAEMON --link0 address=192.168.80.10
pvecm status

# Forge-02 — only after confirming the node is empty and checkpoints passed
pvecm add 192.168.80.10 --use_ssh 1 --link0 address=192.168.80.14

# Forge-01 — only after both members are online
pvecm qdevice setup 192.168.80.15
pvecm status
corosync-qdevice-tool -s -v
```

7. Restore Forge-02's original fixed restricted observer/backup authorization entries and its existing enterprise HTTPS certificate. The forced-command executables are absent on Forge-01; no generic shell-command wrapper was deployed. Verify the commands through their normal callers.
8. Restore Forge-02's read-only NFS access using node-scoped `ISO-FORGE02` and `BACKUP-RECOVERY`. Remove its obsolete unused `/mnt/pve/ISO` mount. Do not attach the writable VM export to the new host until guest-placement and storage-ownership checks are complete.
9. Update Phoenix: cluster membership, vote counts, witness placement and dependencies, and node-scoped storage. Filter cluster-wide guest results by owning node so Forge-01 guests are never presented as hosted by Forge-02. Exclude node-disabled stores from that node's dependency failures.
10. Verify both host HTTPS interfaces with hostname and CA validation; both member/service states; TLS witness connections; unchanged running guests; and a fresh encrypted post-join configuration backup. Verify Phoenix through its deployed API and visible Systems & recovery workflow.

Actual site-specific provisioning scripts accompany this runbook in [the implementation directory](../../implementations/proxmox/cluster/README.md). They require the established protected access helpers and are not an unauthenticated one-command installer. Public keys are read at runtime; credentials are excluded from Git.

## Acceptance and remaining work

Both management endpoints returned HTTPS 200 with certificate verification. Corosync, qdevice, Proxmox, Wazuh, Elastic Agent and logging services were active on both hosts. Quorum connections explicitly reported TLS active with client certificates. No host power-loss or partition test was performed. A controller-replacement sync failure dated 2026-10-21 was observed on Forge-01; it predates this cluster change and was not silently cleared or rerun.

Remaining: witness Wazuh/Fleet enrollment and independent configuration backup; physical-host guarded update policy including explicit Proxmox package handling; guest VLAN commissioning and placement; writable shared-storage coordination; per-guest backup policies on Forge-02; isolated restore and failure-mode acceptance. Do not label this configuration as automatic VM HA.

## Recovery and stop conditions

Stop before joining if backups fail, the new node contains guests, time/transport checks fail, storage scope is ambiguous or the independent witness cannot be authenticated. Stop rollout if a running guest changes state, trusted management access fails or quorum fails to converge.

Cluster rollback is not a blind copy of the pre-join database. Isolate a member before any node removal or configuration restoration; follow Proxmox's documented procedure with current backups and explicit maintenance planning. Never force expected votes to one as a permanent workaround. A missing witness with both hosts alive is distinct from losing one host and the witness simultaneously. Existing evidence and encrypted checkpoints remain available for diagnosis.
