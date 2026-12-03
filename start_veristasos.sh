#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -x "./venv/bin/python" ]; then
  PY_CMD="./venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PY_CMD="python3"
else
  PY_CMD="python"
fi

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
echo "============================================================"
echo " VERISTASOS — DIGITAL TRUST & DEEPSHIELD"
echo "============================================================"
echo " Laptop Web UI      : http://127.0.0.1:8000/"
if [ -n "${LAN_IP:-}" ]; then
  echo " Phone (Same Wi-Fi) : http://${LAN_IP}:8000/"
fi
echo " API Docs           : http://127.0.0.1:8000/docs"
echo "============================================================"

exec "$PY_CMD" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --app-dir backend
