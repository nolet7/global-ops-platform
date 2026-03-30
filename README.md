# Global Ops Platform

A global platform for workforce device operations, print service assurance, digital experience monitoring, and security-aware support automation.

## Included in this starter
- device-registry-service
- support-automation-service
- frontend-ops-portal
- PostgreSQL
- Redis
- NATS
- OpenTelemetry Collector
- Prometheus
- Tempo
- Grafana

## Start
docker compose up -d --build

## URLs
- Frontend: http://localhost:3001
- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090
- Tempo: http://localhost:3200
- Device Registry API: http://localhost:8001
- Support Automation API: http://localhost:8004

## Grafana login
- username: admin
- password: admin123

## Stop
docker compose down

## Reset everything
docker compose down -v
