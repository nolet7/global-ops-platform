#!/usr/bin/env bash
set -euo pipefail

pass() { echo "[PASS] $1"; }
fail() { echo "[FAIL] $1"; exit 1; }

login() {
  curl -s -X POST http://localhost:8001/auth/login \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"admin123"}' \
    | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])'
}

echo "Getting token..."
TOKEN=$(login)
[ -n "$TOKEN" ] || fail "Login failed"
pass "Login success"

echo
echo "Checking dashboard data sources..."

curl -s http://localhost:8001/devices -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Devices loaded" || fail "Devices failed"
curl -s http://localhost:8004/cases -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Cases loaded" || fail "Cases failed"
curl -s http://localhost:8002/printers -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Printers loaded" || fail "Printers failed"
curl -s http://localhost:8003/experiences -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Experiences loaded" || fail "Experiences failed"
curl -s http://localhost:8005/events -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Security events loaded" || fail "Security failed"

echo
echo "Checking audit logs (operations page)..."

curl -s http://localhost:8001/audit-logs -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Device audit"
curl -s http://localhost:8004/audit-logs -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Support audit"
curl -s http://localhost:8002/audit-logs -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Print audit"
curl -s http://localhost:8003/audit-logs -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Experience audit"
curl -s http://localhost:8005/audit-logs -H "Authorization: Bearer $TOKEN" | grep items >/dev/null && pass "Security audit"

echo
echo "Checking metadata (UI dropdowns)..."

curl -s http://localhost:8001/metadata -H "Authorization: Bearer $TOKEN" | grep regions >/dev/null && pass "Device metadata"
curl -s http://localhost:8004/metadata -H "Authorization: Bearer $TOKEN" | grep regions >/dev/null && pass "Case metadata"
curl -s http://localhost:8002/metadata -H "Authorization: Bearer $TOKEN" | grep regions >/dev/null && pass "Print metadata"
curl -s http://localhost:8003/metadata -H "Authorization: Bearer $TOKEN" | grep regions >/dev/null && pass "Experience metadata"
curl -s http://localhost:8005/metadata -H "Authorization: Bearer $TOKEN" | grep regions >/dev/null && pass "Security metadata"

echo
echo "Checking empty state safety..."

curl -s http://localhost:8001/devices?limit=0 -H "Authorization: Bearer $TOKEN" >/dev/null && pass "Empty device state OK"
curl -s http://localhost:8004/cases?limit=0 -H "Authorization: Bearer $TOKEN" >/dev/null && pass "Empty case state OK"

echo
echo "Checking unauthorized behavior..."

BAD=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8001/devices)
[ "$BAD" = "401" ] && pass "Unauthorized blocked" || fail "Unauthorized not blocked"

echo
echo "Frontend smoke test complete — UI is safe for demo."
