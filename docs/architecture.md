# Architecture

## Current starter slice
- frontend-ops-portal
- device-registry-service
- support-automation-service

## Shared platform services
- PostgreSQL
- Redis
- NATS
- OpenTelemetry Collector
- Prometheus
- Tempo
- Grafana

## Flow
1. User opens frontend.
2. User registers a device.
3. Frontend calls device-registry-service.
4. Device-registry-service emits telemetry to OpenTelemetry Collector.
5. User creates a support case.
6. Support-automation-service checks device-registry-service for the referenced device.
7. Support case is stored in memory.
8. Telemetry is exported to Tempo through the Collector.

## Next services to add
- print-assurance-service
- experience-monitor-service
- security-correlation-service

## Next platform steps
- persistent database tables
- async event publishing
- Kubernetes deployment
- Helm charts
- Argo CD
- multi-region clusters
