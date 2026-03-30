#!/usr/bin/env bash
set -e

DOMAIN="${1:-your-domain.example}"
CONF_SRC_HTTP="deploy/https/global-ops-platform.conf"
CONF_SRC_HTTPS="deploy/https/global-ops-platform-ssl.conf"

echo "Using domain: $DOMAIN"

sed "s/your-domain\.example/$DOMAIN/g" "$CONF_SRC_HTTP" | sudo tee /etc/nginx/sites-available/global-ops-platform >/dev/null
sudo ln -sf /etc/nginx/sites-available/global-ops-platform /etc/nginx/sites-enabled/global-ops-platform

sudo nginx -t
sudo systemctl reload nginx

echo
echo "[NEXT] Issue cert:"
echo "sudo certbot --nginx -d $DOMAIN"

echo
echo "[AFTER CERT]"
echo "sed \"s/your-domain\\.example/$DOMAIN/g\" $CONF_SRC_HTTPS | sudo tee /etc/nginx/sites-available/global-ops-platform >/dev/null"
echo "sudo nginx -t && sudo systemctl reload nginx"
