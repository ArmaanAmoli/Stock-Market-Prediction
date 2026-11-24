#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if timeout 2s curl -fsS http://localhost:3000 >/dev/null 2>&1; then
  echo "Port 3000 is already in use. Stop the existing frontend before running the managed check." >&2
  exit 1
fi

setsid pnpm start >/tmp/marketlens-browser-smoke-next.log 2>&1 &
frontend_pid=$!
cleanup() {
  kill -- -"$frontend_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

ready=0
for _ in $(seq 1 45); do
  if timeout 2s curl -fsS http://localhost:3000 >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 1
done
if [ "$ready" -ne 1 ]; then
  echo "Frontend did not become ready within 45 seconds; see /tmp/marketlens-browser-smoke-next.log" >&2
  exit 1
fi

timeout --signal=TERM --kill-after=5s 240s pnpm test:browser
