#!/usr/bin/env bash
set -Eeuo pipefail

# Guardian supervision must run even if API liveness fails.
# Failure here is logged without suppressing the existing API recovery path.
if ! /usr/bin/python3 /usr/local/lib/daemon/watchdog_supervision.py; then
    logger -p daemon.err -t daemon-watchdog-supervision "Guardian supervision failed; inspect local service evidence" || true
fi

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
