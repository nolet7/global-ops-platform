#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

echo "Stopping stack and removing containers..."
docker compose down

echo "Removing Postgres volume for clean demo reset..."
docker volume rm global-ops-platform_postgres_data 2>/dev/null || true

echo "Rebuilding and starting stack..."
docker compose up -d --build

echo "Waiting for services to become healthy..."
for i in {1..60}; do
  ok=0

  curl -fsS http://localhost:8001/health >/dev/null 2>&1 && ok=$((ok+1)) || true
  curl -fsS http://localhost:8002/health >/dev/null 2>&1 && ok=$((ok+1)) || true
  curl -fsS http://localhost:8003/health >/dev/null 2>&1 && ok=$((ok+1)) || true
  curl -fsS http://localhost:8004/health >/dev/null 2>&1 && ok=$((ok+1)) || true
  curl -fsS http://localhost:8005/health >/dev/null 2>&1 && ok=$((ok+1)) || true

  if [ "$ok" -eq 5 ]; then
    echo "All app services are healthy."
    break
  fi

  sleep 2

  if [ "$i" -eq 60 ]; then
    echo "Timed out waiting for services."
    docker compose ps
    exit 1
  fi
done

echo
echo "Running seed script..."
./scripts/seed-demo.sh

echo
echo "Running smoke tests..."
./scripts/smoke-test.sh

echo
echo "Reset complete."
echo "Open: http://localhost:3001"
echo "If browser session looks stale, run in browser devtools console:"
echo 'localStorage.removeItem("gop-session"); location.reload();'
