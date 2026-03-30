#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

login() {
  local port="$1"
  curl -s -X POST "http://localhost:${port}/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"admin123"}' \
    | python3 -c 'import sys, json; print(json.load(sys.stdin)["access_token"])'
}

DEVICE_TOKEN="$(login 8001)"
PRINT_TOKEN="$(login 8002)"
EXPERIENCE_TOKEN="$(login 8003)"
SUPPORT_TOKEN="$(login 8004)"
SECURITY_TOKEN="$(login 8005)"

echo "Seeding devices..."
curl -s -X POST http://localhost:8001/devices \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${DEVICE_TOKEN}" \
  -d '{
    "device_id":"sup-dev-010",
    "serial_number":"LAP-10010",
    "user_name":"maria.jones",
    "region":"us-east",
    "model":"EliteBook 840",
    "status":"active",
    "firmware_version":"1.0.1"
  }' || true
echo

curl -s -X POST http://localhost:8001/devices \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${DEVICE_TOKEN}" \
  -d '{
    "device_id":"sup-dev-011",
    "serial_number":"LAP-10011",
    "user_name":"david.chen",
    "region":"us-east",
    "model":"Latitude 7440",
    "status":"active",
    "firmware_version":"1.0.2"
  }' || true
echo

echo "Seeding support cases..."
curl -s -X POST http://localhost:8004/cases \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${SUPPORT_TOKEN}" \
  -d '{
    "case_id":"sup-case-010",
    "device_id":"sup-dev-010",
    "region":"us-east",
    "severity":"medium",
    "status":"open",
    "summary":"Laptop battery drains too quickly"
  }' || true
echo

curl -s -X POST http://localhost:8004/cases \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${SUPPORT_TOKEN}" \
  -d '{
    "case_id":"sup-case-011",
    "device_id":"sup-dev-011",
    "region":"us-east",
    "severity":"high",
    "status":"in_progress",
    "summary":"VPN disconnects every 10 minutes"
  }' || true
echo

echo "Seeding printers..."
curl -s -X POST http://localhost:8002/printers \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${PRINT_TOKEN}" \
  -d '{
    "printer_id":"prt-010",
    "site_name":"Miami-HQ-2F",
    "region":"us-east",
    "queue_status":"healthy",
    "printer_status":"online",
    "toner_level":88,
    "failed_jobs":0,
    "model":"HP LaserJet Enterprise MFP"
  }' || true
echo

curl -s -X POST http://localhost:8002/printers \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${PRINT_TOKEN}" \
  -d '{
    "printer_id":"prt-011",
    "site_name":"Dallas-HQ-3F",
    "region":"us-east",
    "queue_status":"degraded",
    "printer_status":"warning",
    "toner_level":19,
    "failed_jobs":5,
    "model":"Brother HL-L6400DW"
  }' || true
echo

echo "Seeding experiences..."
curl -s -X POST http://localhost:8003/experiences \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${EXPERIENCE_TOKEN}" \
  -d '{
    "endpoint_id":"exp-010",
    "app_name":"Workforce Portal",
    "region":"us-east",
    "status":"healthy",
    "latency_ms":110,
    "availability_pct":99.95,
    "error_rate_pct":0.05,
    "active_users":220
  }' || true
echo

curl -s -X POST http://localhost:8003/experiences \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${EXPERIENCE_TOKEN}" \
  -d '{
    "endpoint_id":"exp-011",
    "app_name":"Service Desk Portal",
    "region":"us-east",
    "status":"degraded",
    "latency_ms":540,
    "availability_pct":98.7,
    "error_rate_pct":2.8,
    "active_users":145
  }' || true
echo

echo "Seeding security events..."
curl -s -X POST http://localhost:8005/events \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${SECURITY_TOKEN}" \
  -d '{
    "event_id":"sec-010",
    "title":"Suspicious login attempts",
    "source":"identity",
    "severity":"high",
    "region":"us-east",
    "status":"open",
    "asset_id":"sup-dev-010",
    "correlation_key":"corr-010",
    "description":"Multiple failed sign-ins detected"
  }' || true
echo

curl -s -X POST http://localhost:8005/events \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${SECURITY_TOKEN}" \
  -d '{
    "event_id":"sec-011",
    "title":"Endpoint malware suspicion",
    "source":"edr",
    "severity":"medium",
    "region":"us-east",
    "status":"open",
    "asset_id":"sup-dev-010",
    "correlation_key":"corr-011",
    "description":"Malware-like behavior detected on endpoint"
  }' || true
echo

echo
echo "Summary:"
curl -s http://localhost:8001/devices -H "Authorization: Bearer ${DEVICE_TOKEN}"
echo
curl -s http://localhost:8004/cases -H "Authorization: Bearer ${SUPPORT_TOKEN}"
echo
curl -s http://localhost:8002/printers -H "Authorization: Bearer ${PRINT_TOKEN}"
echo
curl -s http://localhost:8003/experiences -H "Authorization: Bearer ${EXPERIENCE_TOKEN}"
echo
curl -s http://localhost:8005/events -H "Authorization: Bearer ${SECURITY_TOKEN}"
echo
