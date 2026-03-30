#!/usr/bin/env bash
set -e

echo "== Validate Global Ops Platform =="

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
check_url "frontend-proxy" "http://localhost:8080"
check_url "device-health" "http://localhost:8001/health"
check_url "print-health" "http://localhost:8002/health"
check_url "experience-health" "http://localhost:8003/health"
check_url "support-health" "http://localhost:8004/health"
check_url "security-health" "http://localhost:8005/health"

AUTH_CODE=$(curl -s -o /tmp/gop-auth.out -w "%{http_code}" \
  -X POST http://localhost:8080/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}')

if [ "$AUTH_CODE" = "200" ]; then
  echo "[PASS] proxy login"
else
  echo "[FAIL] proxy login"
  cat /tmp/gop-auth.out
  exit 1
fi

AUTH_CODE_3001=$(curl -s -o /tmp/gop-auth-3001.out -w "%{http_code}" \
  -X POST http://localhost:3001/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}')

if [ "$AUTH_CODE_3001" = "200" ]; then
  echo "[PASS] direct login"
else
  echo "[FAIL] direct login"
  cat /tmp/gop-auth-3001.out
  exit 1
fi

echo
echo "All validations passed."
