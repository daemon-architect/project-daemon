#!/usr/bin/env bash
set -Eeuo pipefail

URL="http://127.0.0.1:9400/api/v1/health"
SERVICE="phoenix-api.service"

if ! systemctl is-active --quiet "$SERVICE"; then
    systemctl restart "$SERVICE"
    exit 0
fi

if ! curl -fsS \
    --connect-timeout 2 \
    --max-time 5 \
    "$URL" >/dev/null
then
    systemctl restart "$SERVICE"
fi

# Supervise the fixed collector guardian after API liveness.
/usr/bin/python3 /usr/local/lib/daemon/watchdog_supervision.py
