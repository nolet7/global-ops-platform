# Global Ops Platform Domain + HTTPS Checklist

- [ ] Application works on http://localhost:8080
- [ ] DNS A record points domain to target VM/public IP
- [ ] Ports 80 and 443 are open
- [ ] Host-level NGINX installed
- [ ] HTTP reverse proxy config copied into /etc/nginx/sites-available/
- [ ] Config enabled in /etc/nginx/sites-enabled/
- [ ] nginx -t passes
- [ ] Certbot installed
- [ ] Let's Encrypt certificate issued
- [ ] HTTPS config enabled
- [ ] HTTP redirects to HTTPS
- [ ] Login works through domain
