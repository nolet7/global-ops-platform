#!/usr/bin/env bash
set -e

echo "== Starting Global Ops Platform =="

docker compose up -d --build
docker compose -f docker-compose.yml -f docker-compose.deploy.yml up -d reverse-proxy

echo
echo "== Waiting for services =="
sleep 8

docker compose ps
echo
echo "Frontend direct:  http://localhost:3001"
echo "Frontend proxy:   http://localhost:8080"
