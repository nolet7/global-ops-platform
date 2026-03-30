# Global Ops Platform - Go Live Runbook

## Deployment order
1. Pull latest code
2. Validate .env values
3. Build containers
4. Start backend services
5. Start frontend
6. Run release check
7. Run smoke tests
8. Verify UI manually

## Commands
```bash
cd ~/projects/global-ops-platform
docker compose down
docker compose up -d --build
./scripts/release-check.sh
./scripts/smoke-test.sh
Manual validation
Login works
Dashboard renders
Devices page renders
Cases page renders
Print page renders
Experience page renders
Security page renders
Operations page renders
Rollback
cd ~/projects/global-ops-platform
cp docker-compose.phase7.bak docker-compose.yml
docker compose down
docker compose up -d --build
Known checks
All /health endpoints must return success
Frontend must open on port 3200
Smoke tests must pass before release
