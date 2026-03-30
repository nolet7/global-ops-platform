#!/usr/bin/env bash
set -e

echo "== Global Ops Platform Deploy Check =="

check_url () {
  local name="$1"
  local url="$2"
  if curl -fsS "$url" >/dev/null 2>&1; then
    echo "[PASS] $name"
  else
    echo "[FAIL] $name -> $url"
    exit 1
  fi
}

check_url "frontend-direct" "http://localhost:3001"
check_url "reverse-proxy" "http://localhost:8080"
check_url "device-registry-service" "http://localhost:8001/health"
check_url "print-assurance-service" "http://localhost:8002/health"
check_url "experience-monitor-service" "http://localhost:8003/health"
check_url "support-automation-service" "http://localhost:8004/health"
check_url "security-correlation-service" "http://localhost:8005/health"

echo
echo "Deploy check passed."
