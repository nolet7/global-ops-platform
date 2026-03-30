# Global Ops Platform - Phase 7 Release Checklist

## 1. Core service health
- [ ] device-registry-service healthy
- [ ] print-assurance-service healthy
- [ ] experience-monitor-service healthy
- [ ] support-automation-service healthy
- [ ] security-correlation-service healthy

## 2. Frontend validation
- [ ] Dashboard loads
- [ ] Devices page loads
- [ ] Cases page loads
- [ ] Print page loads
- [ ] Experience page loads
- [ ] Security page loads
- [ ] Operations page loads
- [ ] Login works
- [ ] Logout works

## 3. Functional validation
- [ ] Create device works
- [ ] Create/update case works
- [ ] Metadata endpoints work
- [ ] List endpoints work
- [ ] Operations activity renders correctly

## 4. Data and config
- [ ] No hardcoded localhost values that will break deployment
- [ ] Environment variables documented
- [ ] Secrets separated from source files
- [ ] Seed/demo data strategy documented

## 5. Deployment readiness
- [ ] Docker images build successfully
- [ ] docker compose up works from clean state
- [ ] Health checks are defined
- [ ] Restart policy is defined
- [ ] Reverse proxy routing verified
- [ ] CORS verified
- [ ] Port mapping documented

## 6. Go-live readiness
- [ ] Rollback steps documented
- [ ] Smoke test script ready
- [ ] Deployment order documented
- [ ] Known issues documented
