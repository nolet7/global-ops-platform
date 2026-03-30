#!/usr/bin/env bash
set -euo pipefail

pass() { echo "[PASS] $1"; }
fail() { echo "[FAIL] $1"; exit 1; }

login() {
  local port="$1"
  local username="$2"
  local password="$3"
  curl -s -X POST "http://localhost:${port}/auth/login" \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"${username}\",\"password\":\"${password}\"}" \
    | python3 -c 'import sys, json; data=json.load(sys.stdin); print(data.get("access_token",""))'
}

expect_nonempty_token() {
  local token="$1"
  local name="$2"
  [ -n "$token" ] || fail "$name login"
  pass "$name login"
}

expect_status() {
  local expected="$1"
  local method="$2"
  local url="$3"
  local token="$4"
  local data="${5:-}"

  local actual
  if [ -n "$data" ]; then
    actual=$(curl -s -o /tmp/rbac_out.$$ -w "%{http_code}" -X "$method" "$url" \
      -H "Content-Type: application/json" \
      -H "Authorization: Bearer ${token}" \
      -d "$data")
  else
    actual=$(curl -s -o /tmp/rbac_out.$$ -w "%{http_code}" -X "$method" "$url" \
      -H "Authorization: Bearer ${token}")
  fi

  if [ "$actual" = "$expected" ]; then
    pass "$method $url returned $expected"
  else
    echo "Response body:"
    cat /tmp/rbac_out.$$ || true
    rm -f /tmp/rbac_out.$$
    fail "$method $url expected $expected but got $actual"
  fi
  rm -f /tmp/rbac_out.$$
}

echo "Logging in as viewer..."
VIEWER_DEVICE_TOKEN="$(login 8001 viewer viewer123)"
VIEWER_SUPPORT_TOKEN="$(login 8004 viewer viewer123)"
VIEWER_PRINT_TOKEN="$(login 8002 viewer viewer123)"
VIEWER_EXPERIENCE_TOKEN="$(login 8003 viewer viewer123)"
VIEWER_SECURITY_TOKEN="$(login 8005 viewer viewer123)"

expect_nonempty_token "$VIEWER_DEVICE_TOKEN" "viewer device"
expect_nonempty_token "$VIEWER_SUPPORT_TOKEN" "viewer support"
expect_nonempty_token "$VIEWER_PRINT_TOKEN" "viewer print"
expect_nonempty_token "$VIEWER_EXPERIENCE_TOKEN" "viewer experience"
expect_nonempty_token "$VIEWER_SECURITY_TOKEN" "viewer security"

echo
echo "Logging in as operator..."
OP_DEVICE_TOKEN="$(login 8001 operator operator123)"
OP_SUPPORT_TOKEN="$(login 8004 operator operator123)"
OP_PRINT_TOKEN="$(login 8002 operator operator123)"
OP_EXPERIENCE_TOKEN="$(login 8003 operator operator123)"
OP_SECURITY_TOKEN="$(login 8005 operator operator123)"

expect_nonempty_token "$OP_DEVICE_TOKEN" "operator device"
expect_nonempty_token "$OP_SUPPORT_TOKEN" "operator support"
expect_nonempty_token "$OP_PRINT_TOKEN" "operator print"
expect_nonempty_token "$OP_EXPERIENCE_TOKEN" "operator experience"
expect_nonempty_token "$OP_SECURITY_TOKEN" "operator security"

echo
echo "Logging in as admin..."
ADMIN_DEVICE_TOKEN="$(login 8001 admin admin123)"
ADMIN_SUPPORT_TOKEN="$(login 8004 admin admin123)"
ADMIN_PRINT_TOKEN="$(login 8002 admin admin123)"
ADMIN_EXPERIENCE_TOKEN="$(login 8003 admin admin123)"
ADMIN_SECURITY_TOKEN="$(login 8005 admin admin123)"

expect_nonempty_token "$ADMIN_DEVICE_TOKEN" "admin device"
expect_nonempty_token "$ADMIN_SUPPORT_TOKEN" "admin support"
expect_nonempty_token "$ADMIN_PRINT_TOKEN" "admin print"
expect_nonempty_token "$ADMIN_EXPERIENCE_TOKEN" "admin experience"
expect_nonempty_token "$ADMIN_SECURITY_TOKEN" "admin security"

echo
echo "Viewer read tests..."
expect_status 200 GET "http://localhost:8001/devices" "$VIEWER_DEVICE_TOKEN"
expect_status 200 GET "http://localhost:8004/cases" "$VIEWER_SUPPORT_TOKEN"
expect_status 200 GET "http://localhost:8002/printers" "$VIEWER_PRINT_TOKEN"
expect_status 200 GET "http://localhost:8003/experiences" "$VIEWER_EXPERIENCE_TOKEN"
expect_status 200 GET "http://localhost:8005/events" "$VIEWER_SECURITY_TOKEN"

echo
echo "Viewer write-block tests..."
expect_status 403 POST "http://localhost:8001/devices" "$VIEWER_DEVICE_TOKEN" '{
  "device_id":"rbac-viewer-dev",
  "serial_number":"RBAC-0001",
  "user_name":"viewer.user",
  "region":"us-east",
  "model":"EliteBook 840",
  "status":"active",
  "firmware_version":"1.0.0"
}'
expect_status 403 POST "http://localhost:8004/cases" "$VIEWER_SUPPORT_TOKEN" '{
  "case_id":"rbac-viewer-case",
  "device_id":"sup-dev-010",
  "region":"us-east",
  "severity":"medium",
  "status":"open",
  "summary":"viewer should not create"
}'
expect_status 403 POST "http://localhost:8002/printers" "$VIEWER_PRINT_TOKEN" '{
  "printer_id":"rbac-viewer-printer",
  "site_name":"RBAC Site",
  "region":"us-east",
  "queue_status":"healthy",
  "printer_status":"online",
  "toner_level":90,
  "failed_jobs":0,
  "model":"HP LaserJet Enterprise MFP"
}'
expect_status 403 POST "http://localhost:8003/experiences" "$VIEWER_EXPERIENCE_TOKEN" '{
  "endpoint_id":"rbac-viewer-exp",
  "app_name":"RBAC App",
  "region":"us-east",
  "status":"healthy",
  "latency_ms":100,
  "availability_pct":99.9,
  "error_rate_pct":0.1,
  "active_users":10
}'
expect_status 403 POST "http://localhost:8005/events" "$VIEWER_SECURITY_TOKEN" '{
  "event_id":"rbac-viewer-sec",
  "title":"viewer should not create",
  "source":"identity",
  "severity":"medium",
  "region":"us-east",
  "status":"open",
  "asset_id":"sup-dev-010",
  "correlation_key":"rbac-viewer",
  "description":"viewer blocked"
}'

echo
echo "Operator create tests..."
expect_status 200 POST "http://localhost:8001/devices" "$OP_DEVICE_TOKEN" '{
  "device_id":"rbac-op-dev",
  "serial_number":"RBAC-1001",
  "user_name":"operator.user",
  "region":"us-east",
  "model":"EliteBook 840",
  "status":"active",
  "firmware_version":"1.0.1"
}'
expect_status 200 POST "http://localhost:8004/cases" "$OP_SUPPORT_TOKEN" '{
  "case_id":"rbac-op-case",
  "device_id":"rbac-op-dev",
  "region":"us-east",
  "severity":"medium",
  "status":"open",
  "summary":"operator can create case"
}'
expect_status 200 POST "http://localhost:8002/printers" "$OP_PRINT_TOKEN" '{
  "printer_id":"rbac-op-printer",
  "site_name":"RBAC Operator Site",
  "region":"us-east",
  "queue_status":"healthy",
  "printer_status":"online",
  "toner_level":75,
  "failed_jobs":0,
  "model":"Brother HL-L6400DW"
}'
expect_status 200 POST "http://localhost:8003/experiences" "$OP_EXPERIENCE_TOKEN" '{
  "endpoint_id":"rbac-op-exp",
  "app_name":"RBAC App",
  "region":"us-east",
  "status":"healthy",
  "latency_ms":120,
  "availability_pct":99.9,
  "error_rate_pct":0.1,
  "active_users":25
}'
expect_status 200 POST "http://localhost:8005/events" "$OP_SECURITY_TOKEN" '{
  "event_id":"rbac-op-sec",
  "title":"operator can create event",
  "source":"identity",
  "severity":"medium",
  "region":"us-east",
  "status":"open",
  "asset_id":"rbac-op-dev",
  "correlation_key":"rbac-op",
  "description":"operator created event"
}'

echo
echo "Operator delete-block tests..."
expect_status 403 DELETE "http://localhost:8004/cases/rbac-op-case" "$OP_SUPPORT_TOKEN"
expect_status 403 DELETE "http://localhost:8002/printers/rbac-op-printer" "$OP_PRINT_TOKEN"
expect_status 403 DELETE "http://localhost:8003/experiences/rbac-op-exp" "$OP_EXPERIENCE_TOKEN"
expect_status 403 DELETE "http://localhost:8005/events/rbac-op-sec" "$OP_SECURITY_TOKEN"

echo
echo "Admin delete tests..."
expect_status 200 DELETE "http://localhost:8004/cases/rbac-op-case" "$ADMIN_SUPPORT_TOKEN"
expect_status 200 DELETE "http://localhost:8002/printers/rbac-op-printer" "$ADMIN_PRINT_TOKEN"
expect_status 200 DELETE "http://localhost:8003/experiences/rbac-op-exp" "$ADMIN_EXPERIENCE_TOKEN"
expect_status 200 DELETE "http://localhost:8005/events/rbac-op-sec" "$ADMIN_SECURITY_TOKEN"

echo
echo "RBAC validation complete."
