#!/usr/bin/env bash
set -e

echo "== VM prerequisite check =="

command -v git >/dev/null 2>&1 && echo "[PASS] git" || { echo "[FAIL] git"; exit 1; }
command -v docker >/dev/null 2>&1 && echo "[PASS] docker" || { echo "[FAIL] docker"; exit 1; }
docker compose version >/dev/null 2>&1 && echo "[PASS] docker compose" || { echo "[FAIL] docker compose"; exit 1; }
command -v curl >/dev/null 2>&1 && echo "[PASS] curl" || { echo "[FAIL] curl"; exit 1; }

echo
echo "[DONE] Host looks ready"
