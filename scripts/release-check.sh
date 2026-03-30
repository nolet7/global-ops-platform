#!/usr/bin/env bash
set -e

echo "== Global Ops Platform Release Check =="

check_url () {
  local name="$1"
  local url="$2"
  if curl -fsS "$url" >/dev/null 2>&1; then
    echo "[PASS] $name"
  else
    echo "[FAIL] $name -> $url"
    exit 1
  fi
}

check_url "reverse-proxy" "http://localhost:8080"

echo
echo "Release check passed."
