#!/usr/bin/env bash
set -e

APP_DIR="${APP_DIR:-$HOME/global-ops-platform}"

echo "== Deploy Global Ops Platform on VM =="

if [ ! -d "$APP_DIR" ]; then
  echo "[FAIL] App directory not found: $APP_DIR"
  exit 1
fi

cd "$APP_DIR"

docker compose up -d --build
docker compose -f docker-compose.yml -f docker-compose.deploy.yml up -d reverse-proxy

echo
echo "Waiting for services..."
sleep 15

./scripts/validate-all.sh
./scripts/smoke-test.sh

echo
echo "[DONE] Deployment successful"
echo "Direct UI:  http://$(hostname -I | awk '{print $1}'):3001"
echo "Proxy UI:   http://$(hostname -I | awk '{print $1}'):8080"
