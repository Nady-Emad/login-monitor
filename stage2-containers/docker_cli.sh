#!/usr/bin/env bash
# Stage 2 WITHOUT Docker Compose: plain `docker` commands (the course requirement; Compose is optional).
# Usage:  DB_PASSWORD='ChooseLabPassw0rd' bash stage2-containers/docker_cli.sh
# Use EITHER this script OR docker compose, not both at the same time (same container names).
set -euo pipefail
: "${DB_PASSWORD:?ERROR: set DB_PASSWORD first}"
cd "$(dirname "${BASH_SOURCE[0]}")/.."

docker network create lmnet 2>/dev/null || true          # user-defined network: containers find each other by name
docker volume create lm-pgdata >/dev/null                 # named volume: data survives container removal

docker build -t loginmonitor:1.0 app                      # build the application image from app/Dockerfile

docker rm -f lm-app lm-db 2>/dev/null || true             # the volume is NOT removed by this

docker run -d --name lm-db --network lmnet --restart unless-stopped \
  -v lm-pgdata:/var/lib/postgresql/data \
  -e POSTGRES_DB=loginmonitor -e POSTGRES_USER=lmuser -e POSTGRES_PASSWORD="$DB_PASSWORD" \
  postgres:16-alpine

docker run -d --name lm-app --network lmnet --restart unless-stopped \
  -p 8082:8000 \
  -e DB_HOST=lm-db -e DB_NAME=loginmonitor -e DB_USER=lmuser -e DB_PASSWORD="$DB_PASSWORD" \
  loginmonitor:1.0

echo "Started. Open http://localhost:8082  (the app waits for the database automatically)"
echo "Check:   curl http://localhost:8082/ready"
