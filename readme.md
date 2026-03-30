# Global Ops Platform

Global Ops Platform is a multi-domain operations portal that unifies:

- device operations
- support automation
- print assurance
- experience monitoring
- security correlation
- centralized audit visibility

## Core Capabilities

### Device Registry
Track managed endpoints with:
- device ID
- serial number
- assigned user
- region
- model
- lifecycle status
- firmware version

### Support Automation
Create and manage support cases tied to real devices:
- case ID
- device association
- severity
- status
- summary

### Print Assurance
Monitor printer fleet health:
- printer ID
- site
- region
- queue status
- printer status
- toner level
- failed jobs

### Experience Monitoring
Track service and endpoint experience:
- endpoint ID
- app name
- region
- health status
- latency
- availability
- error rate
- active users

### Security Correlation
Track security events alongside operational assets:
- event ID
- title
- source
- severity
- region
- status
- asset ID
- correlation key
- description

### Operations Activity
Centralized audit trail across all services:
- timestamp
- service
- actor
- role
- action
- resource type
- resource ID
- details

---

## Architecture

Frontend:
- React-based operations portal

Backend microservices:
- device-registry-service
- support-automation-service
- print-assurance-service
- experience-monitor-service
- security-correlation-service

Platform services:
- PostgreSQL
- Redis
- NATS
- OpenTelemetry Collector
- Prometheus
- Tempo
- Grafana

---

## Authentication and Roles

Demo accounts:

- viewer / viewer123
- operator / operator123
- admin / admin123

Role intent:
- viewer: read-only access
- operator: create and update operational records
- admin: full control including delete operations

---

## How to Run

### Start the platform
```bash
docker compose up -d --build
```

### Reset and reseed demo data
```bash
./scripts/reset-demo.sh
```

### Seed demo data only
```bash
./scripts/seed-demo.sh
```

### Backend smoke tests
```bash
./scripts/smoke-test.sh
```

### RBAC tests
```bash
./scripts/rbac-test.sh
```

### Frontend smoke tests
```bash
./scripts/frontend-smoke.sh
```

---

## Access

Frontend portal:
```text
http://localhost:3001
```

Grafana:
```text
http://localhost:3000
```

Prometheus:
```text
http://localhost:9090
```

Tempo:
```text
http://localhost:3200
```

---

## Demo Flow

1. Log in as admin
2. Show dashboard summary
3. Register a new device
4. Create a support case for that device
5. Create a printer issue
6. Create a degraded experience record
7. Create a security event
8. Show Operations activity feed
9. Return to dashboard and explain the updated metrics

---

## Why this project matters

This project demonstrates:
- multi-service operations design
- authenticated domain workflows
- cross-domain operational visibility
- role-based access validation
- repeatable demo reset and seed flows
- smoke test automation
- SRE-style observability stack integration

It can be used as:
- portfolio project
- interview demo
- internal platform prototype
- operations modernization showcase

