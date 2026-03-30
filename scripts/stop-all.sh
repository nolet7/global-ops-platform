#!/usr/bin/env bash
set -e

echo "== Stopping Global Ops Platform =="

docker compose -f docker-compose.yml -f docker-compose.deploy.yml down
docker compose down

echo
echo "[DONE] Stack stopped."
