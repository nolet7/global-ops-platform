# Global Ops Platform VM Deployment

## 1. Clone the repo
```bash
git clone https://github.com/nolet7/global-ops-platform.git
cd global-ops-platform
2. Check the VM
./deploy/vm/check-host.sh
3. Deploy
./deploy/vm/deploy.sh
4. Access
Direct UI: http://SERVER-IP:3001
Proxy UI: http://SERVER-IP:8080
5. Demo credentials
Username: admin
Password: admin123
6. Validate
./scripts/validate-all.sh
./scripts/smoke-test.sh

