#!/bin/sh
# Read-only checks; run locally on the Proxmox host. No configuration changes.
set -eu
uname -r
pveversion
systemctl is-active pveproxy pvedaemon pve-cluster
systemctl --failed --no-legend
awk '/Bonding Mode:|MII Status:|Number of ports:|Slave Interface:|Speed:/' /proc/net/bonding/bond0
if test -d /sys/module/bnx2x; then
  echo 'FAIL: excluded 10 Gb driver is loaded'; exit 1
fi
printf 'Excluded 10 Gb driver: absent\n'
curl --silent --show-error --insecure --max-time 10 --output /dev/null --write-out 'HTTPS status (trust not checked): %{http_code}\n' https://127.0.0.1:8006/
pvesm status
