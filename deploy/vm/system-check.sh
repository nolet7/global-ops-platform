#!/usr/bin/env bash
set -e

echo "== System Check =="

command -v docker >/dev/null 2>&1 && echo "[PASS] docker installed" || { echo "[FAIL] docker missing"; exit 1; }
docker compose version >/dev/null 2>&1 && echo "[PASS] docker compose available" || { echo "[FAIL] docker compose missing"; exit 1; }
command -v curl >/dev/null 2>&1 && echo "[PASS] curl installed" || { echo "[FAIL] curl missing"; exit 1; }

echo
echo "[DONE] System is ready."
