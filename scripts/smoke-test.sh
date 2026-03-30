#!/usr/bin/env bash
set -euo pipefail

pass() { echo "[PASS] $1"; }
fail() { echo "[FAIL] $1"; exit 1; }

login() {
  local port="$1"
  curl -s -X POST "http://localhost:${port}/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"admin123"}' \
    | python3 -c 'import sys, json; print(json.load(sys.stdin)["access_token"])'
}

expect_ok_health() {
  local port="$1"
  local name="$2"
  local out
  out="$(curl -s "http://localhost:${port}/health")"
  echo "$out" | grep -q '"status":"ok"' || fail "${name} health"
  pass "${name} health"
}

expect_items() {
  local url="$1"
  local token="$2"
  local name="$3"
  local out
  out="$(curl -s "$url" -H "Authorization: Bearer ${token}")"
  echo "$out" | grep -q '"items"' || fail "${name} list"
  pass "${name} list"
}

expect_endpoint() {
  local url="$1"
  local token="$2"
  local name="$3"
  local out
  out="$(curl -s "$url" -H "Authorization: Bearer ${token}")"
  echo "$out" | grep -q '{' || fail "${name}"
  pass "${name}"
}

echo "Checking health endpoints..."
expect_ok_health 8001 "device-registry-service"
expect_ok_health 8002 "print-assurance-service"
expect_ok_health 8003 "experience-monitor-service"
expect_ok_health 8004 "support-automation-service"
expect_ok_health 8005 "security-correlation-service"

echo
echo "Checking logins..."
DEVICE_TOKEN="$(login 8001)" || fail "device login"
PRINT_TOKEN="$(login 8002)" || fail "print login"
EXPERIENCE_TOKEN="$(login 8003)" || fail "experience login"
SUPPORT_TOKEN="$(login 8004)" || fail "support login"
SECURITY_TOKEN="$(login 8005)" || fail "security login"
pass "all logins"

echo
echo "Checking metadata..."
expect_endpoint "http://localhost:8001/metadata" "$DEVICE_TOKEN" "device metadata"
expect_endpoint "http://localhost:8002/metadata" "$PRINT_TOKEN" "print metadata"
expect_endpoint "http://localhost:8003/metadata" "$EXPERIENCE_TOKEN" "experience metadata"
expect_endpoint "http://localhost:8004/metadata" "$SUPPORT_TOKEN" "support metadata"
expect_endpoint "http://localhost:8005/metadata" "$SECURITY_TOKEN" "security metadata"

echo
echo "Checking lists..."
expect_items "http://localhost:8001/devices" "$DEVICE_TOKEN" "devices"
expect_items "http://localhost:8004/cases" "$SUPPORT_TOKEN" "cases"
expect_items "http://localhost:8002/printers" "$PRINT_TOKEN" "printers"
expect_items "http://localhost:8003/experiences" "$EXPERIENCE_TOKEN" "experiences"
expect_items "http://localhost:8005/events" "$SECURITY_TOKEN" "security events"

echo
echo "Checking audit logs..."
expect_items "http://localhost:8001/audit-logs" "$DEVICE_TOKEN" "device audit"
expect_items "http://localhost:8004/audit-logs" "$SUPPORT_TOKEN" "support audit"
expect_items "http://localhost:8002/audit-logs" "$PRINT_TOKEN" "print audit"
expect_items "http://localhost:8003/audit-logs" "$EXPERIENCE_TOKEN" "experience audit"
expect_items "http://localhost:8005/audit-logs" "$SECURITY_TOKEN" "security audit"

echo
echo "All smoke tests passed."
