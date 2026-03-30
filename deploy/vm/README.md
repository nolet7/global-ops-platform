# Global Ops Platform VM Deployment

## Requirements
- Ubuntu server or similar Linux VM
- Docker installed
- Docker Compose available
- curl installed

## Setup
```bash
git clone <your-repo-url> ~/global-ops-platform
cd ~/global-ops-platform
cp .env.example .env
Validate system
./deploy/vm/system-check.sh
Access
Frontend: http://SERVER-IP:3200
Device Registry: http://SERVER-IP:8001/health
Print Assurance: http://SERVER-IP:8002/health
Experience Monitor: http://SERVER-IP:8003/health
Support Automation: http://SERVER-IP:8004/health
Security Correlation: http://SERVER-IP:8005/health
Validate
./scripts/release-check.sh
./scripts/smoke-test.sh
