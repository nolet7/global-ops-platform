#!/usr/bin/env bash
set -e

APP_DIR="${APP_DIR:-$HOME/global-ops-platform}"

echo "== Global Ops Platform VM Deploy =="

if [ ! -d "$APP_DIR" ]; then
  echo "[INFO] Creating app directory: $APP_DIR"
  mkdir -p "$APP_DIR"
fi

cd "$APP_DIR"

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "[INFO] Created .env from .env.example"
fi

docker compose down || true
docker compose up -d --build

echo
echo "[INFO] Waiting for services..."
sleep 8

./scripts/release-check.sh
./scripts/smoke-test.sh

echo
echo "[DONE] Deployment completed successfully."
