#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

echo "============================================================"
echo "GLOBAL OPS PLATFORM - FINAL ENTERPRISE OBSERVABILITY DEMO"
echo "============================================================"
echo

echo "STEP 1 - VERIFY PLATFORM ENDPOINTS"
echo "------------------------------------------------------------"
curl -fsS http://localhost:8001/health && echo
curl -fsS http://localhost:8004/health && echo
echo
echo "Expected:"
echo "- device-registry-service returns status ok"
echo "- support-automation-service returns status ok"
echo

echo "STEP 2 - VERIFY PROMETHEUS BUSINESS METRICS EXIST"
echo "------------------------------------------------------------"
echo "Device business ops:"
curl -fsS 'http://localhost:9090/api/v1/query?query=sum(rate(global_ops_business_operations_total{service_name="device-registry-service"}[5m]))' | jq .
echo
echo "Support business ops:"
curl -fsS 'http://localhost:9090/api/v1/query?query=sum(rate(global_ops_business_operations_total{service_name="support-automation-service"}[5m]))' | jq .
echo
echo "Expected:"
echo "- both queries return non-empty results"
echo

echo "STEP 3 - OPEN THE DEMO SCREENS"
echo "------------------------------------------------------------"
echo "Open these in browser tabs now:"
echo "1. Grafana dashboard:"
echo "   http://localhost:3000"
echo
echo "2. Prometheus alerts:"
echo "   http://localhost:9090/alerts"
echo
echo "3. Alertmanager:"
echo "   http://localhost:9093"
echo
echo "4. Tempo / traces entry point in Grafana Explore"
echo
echo "Grafana dashboard to open:"
echo "Global Ops Enterprise Observability"
echo
echo "Dashboard checks:"
echo "- variable label is 'Selected Service'"
echo "- selected-service business panels render"
echo "- Selected Service Business Alerts panel renders"
echo "- Platform Business Alerts panel renders"
echo

echo "STEP 4 - ADD A PROOF-RUN MARKER NOTE"
echo "------------------------------------------------------------"
echo "In Grafana dashboard annotations, add a marker with:"
echo "- Text: Final proof run started"
echo "- Tags: demo,proof-run"
echo
echo "Expected:"
echo "- marker appears through Proof Run Markers annotation source"
echo

echo "STEP 5 - BASELINE TRAFFIC FOR SUPPORT-AUTOMATION-SERVICE"
echo "------------------------------------------------------------"
echo "Generating healthy support traffic..."
for i in $(seq 1 25); do
  curl -fsS -X POST http://localhost:8004/cases \
    -H 'Content-Type: application/json' \
    -d "{
      \"case_id\":\"sup-demo-ok-$i\",
      \"device_id\":\"dev-demo-$i\",
      \"summary\":\"healthy support request $i\",
      \"severity\":\"medium\",
      \"status\":\"open\"
    }" >/dev/null || true

  curl -fsS http://localhost:8004/cases >/dev/null || true
done
echo "Healthy support traffic sent."
echo
echo "Grafana actions now:"
echo "- set Selected Service = support-automation-service"
echo "- confirm operations panel increases"
echo "- confirm success rate is healthy"
echo "- confirm error rate remains low"
echo "- confirm no firing selected-service alert yet"
echo

echo "STEP 6 - SUPPORT ERROR TEST"
echo "------------------------------------------------------------"
echo "Generating failing support traffic..."
for i in $(seq 1 60); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -X POST http://localhost:8004/cases \
    -H 'Content-Type: application/json' \
    -d "{
      \"case_id\":\"sup-demo-bad\",
      \"device_id\":\"dev-demo-bad-$i\",
      \"summary\":\"duplicate failing support request\",
      \"severity\":\"high\",
      \"status\":\"open\"
    }" || true
done
echo
echo "Expected demo observation window:"
echo "- wait through the alert evaluation window already configured"
echo "- Selected Service Business Success Rate drops"
echo "- Selected Service Business Error Rate rises"
echo "- Selected Service Business Alerts panel shows a firing alert"
echo "- Platform Business Alerts panel shows the same business alert category"
echo "- Prometheus /alerts shows firing business rules"
echo "- Alertmanager shows grouped routed business alert"
echo
echo "Optional annotation to add now:"
echo "- Text: support-automation-service error proof"
echo "- Tags: demo,proof-run,error-test,business-alert"
echo

echo "STEP 7 - TEMPO TRACE PROOF FOR SUPPORT"
echo "------------------------------------------------------------"
echo "In Grafana Explore:"
echo "- open traces for support-automation-service"
echo "- filter around the failing time window"
echo "- open one failed trace"
echo "- show span timeline and business operation path"
echo
echo "Expected:"
echo "- trace proves the request path during the business alert event"
echo

echo "STEP 8 - BASELINE TRAFFIC FOR DEVICE-REGISTRY-SERVICE"
echo "------------------------------------------------------------"
echo "Generating healthy device traffic..."
for i in $(seq 1 25); do
  curl -fsS -X POST http://localhost:8001/devices \
    -H 'Content-Type: application/json' \
    -d "{
      \"device_id\":\"dev-good-$i\",
      \"serial_number\":\"SERIAL-GOOD-$i\",
      \"user_name\":\"user-$i\",
      \"region\":\"us-east\",
      \"model\":\"EliteBook 840\",
      \"status\":\"active\",
      \"firmware_version\":\"1.0.$i\"
    }" >/dev/null || true

  curl -fsS http://localhost:8001/devices >/dev/null || true
done
echo "Healthy device traffic sent."
echo
echo "Grafana actions now:"
echo "- set Selected Service = device-registry-service"
echo "- confirm operations panel increases"
echo "- confirm success rate is healthy before the failure test"
echo

echo "STEP 9 - DEVICE ERROR TEST"
echo "------------------------------------------------------------"
echo "Generating failing device traffic..."
for i in $(seq 1 60); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -X POST http://localhost:8001/devices \
    -H 'Content-Type: application/json' \
    -d "{
      \"device_id\":\"dev-duplicate\",
      \"serial_number\":\"SERIAL-DUPLICATE\",
      \"user_name\":\"user-dup-$i\",
      \"region\":\"us-east\",
      \"model\":\"EliteBook 840\",
      \"status\":\"active\",
      \"firmware_version\":\"9.9.9\"
    }" || true
done
echo
echo "Expected demo observation window:"
echo "- wait through the alert evaluation window already configured"
echo "- Selected Service Business Success Rate drops"
echo "- Selected Service Business Error Rate rises"
echo "- Selected Service Business Alerts panel shows device business alert"
echo "- Platform Business Alerts panel shows device alert too"
echo "- Alertmanager proves routing and inhibition behavior"
echo
echo "Optional annotation to add now:"
echo "- Text: device-registry-service error proof"
echo "- Tags: demo,proof-run,error-test,business-alert"
echo

echo "STEP 10 - FINAL ENTERPRISE STORY WALKTHROUGH"
echo "------------------------------------------------------------"
echo "Presenter flow:"
echo "1. Show healthy dashboard overview"
echo "2. Show Selected Service filter"
echo "3. Show support service business degradation"
echo "4. Show selected-service business alert"
echo "5. Show platform business alert"
echo "6. Show Prometheus firing rule"
echo "7. Show Alertmanager grouped routed alert"
echo "8. Show Tempo failed trace"
echo "9. Repeat for device-registry-service"
echo "10. Return to Grafana for final platform view"
echo

echo "STEP 11 - FINAL PROOF CHECKS"
echo "------------------------------------------------------------"
echo "Run these Prometheus checks after alerts fire:"
echo
echo "Support firing alerts:"
curl -fsS 'http://localhost:9090/api/v1/query?query=ALERTS{alertstate="firing",service_name="support-automation-service"}' | jq .
echo
echo "Device firing alerts:"
curl -fsS 'http://localhost:9090/api/v1/query?query=ALERTS{alertstate="firing",service_name="device-registry-service"}' | jq .
echo
echo "Platform business alerts:"
curl -fsS 'http://localhost:9090/api/v1/query?query=ALERTS{alertstate="firing",alert_type=~"business_slo|business_errors|business_burn"}' | jq .
echo
echo "Expected:"
echo "- results are non-empty during active alert windows"
echo

echo "STEP 12 - RECOVERY / RESET"
echo "------------------------------------------------------------"
echo "No long-running failure loop is left running by this script."
echo "Now allow the alert window to age out and verify recovery:"
echo
echo "Check support alert clear:"
curl -fsS 'http://localhost:9090/api/v1/query?query=ALERTS{service_name="support-automation-service"}' | jq .
echo
echo "Check device alert clear:"
curl -fsS 'http://localhost:9090/api/v1/query?query=ALERTS{service_name="device-registry-service"}' | jq .
echo
echo "Grafana recovery checks:"
echo "- success rates recover"
echo "- error rates fall"
echo "- selected-service alert panel clears"
echo "- platform business alert panel clears"
echo
echo "Optional final annotation:"
echo "- Text: Final proof run completed"
echo "- Tags: demo,proof-run"
echo

echo "============================================================"
echo "FINAL ACCEPTANCE CHECKLIST"
echo "============================================================"
echo "[ ] dashboard polished and readable"
echo "[ ] selected-service business panels work"
echo "[ ] selected-service business alert panel works"
echo "[ ] platform business alert panel works"
echo "[ ] support business alerts proven"
echo "[ ] device business alerts proven"
echo "[ ] alertmanager grouping proven"
echo "[ ] tempo failed trace proven"
echo "[ ] runbook aligned with actual demo flow"
echo "[ ] proof-run markers added"
echo "[ ] alerts clear after recovery window"
echo
echo "Done."
