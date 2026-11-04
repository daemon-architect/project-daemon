#!/usr/bin/env bash
set -euo pipefail
exec /usr/bin/python3 /usr/local/lib/daemon/host_liveness.py --profile /etc/daemon/host-liveness.json
