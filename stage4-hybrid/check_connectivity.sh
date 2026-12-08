#!/usr/bin/env bash
# Week 11 check (Teaching Assistant guidance): can a Pod in minikube reach PostgreSQL on the VM?
# Usage:  bash stage4-hybrid/check_connectivity.sh [VM_IP]        (default 192.168.56.10)
# Optional full login test:  VM_DB_PASSWORD='...' bash stage4-hybrid/check_connectivity.sh 192.168.56.10
set -euo pipefail
VM_IP="${1:-192.168.56.10}"

echo "==> pg_isready from inside the cluster to $VM_IP:5432"
kubectl run pgcheck --rm -i --restart=Never --image=postgres:16-alpine -- \
  pg_isready -h "$VM_IP" -p 5432

if [[ -n "${VM_DB_PASSWORD:-}" ]]; then
  echo "==> authenticated query from inside the cluster"
  kubectl run psqlcheck --rm -i --restart=Never --image=postgres:16-alpine \
    --env="PGPASSWORD=$VM_DB_PASSWORD" -- \
    psql -h "$VM_IP" -U lmuser -d loginmonitor -c "SELECT current_database(), now();"
fi
echo "If you see 'accepting connections' the network path works."
