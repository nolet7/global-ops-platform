#!/usr/bin/env bash
set -euo pipefail

cat <<'FLOW'
Global Ops Platform Demo Flow

1. Open http://localhost:3001
2. Log in as admin / admin123
3. Show dashboard
4. Create a device
5. Create a support case linked to that device
6. Create a printer issue
7. Create a degraded experience record
8. Create a security event
9. Open Operations page
10. Return to dashboard and summarize

Suggested sample records:
- device_id: sup-dev-020
- case_id: sup-case-020
- printer_id: prt-020
- endpoint_id: exp-020
- event_id: sec-020
FLOW

