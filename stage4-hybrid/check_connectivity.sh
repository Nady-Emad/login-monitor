#!/usr/bin/env bash
# Stage 4 connectivity check: can Pods in minikube reach PostgreSQL on the VM?
#
# Usage:
#   bash stage4-hybrid/check_connectivity.sh [VM_IP]                      (default 192.168.56.10)
# Optional extras (environment variables, nothing is stored):
#   VM_DB_PASSWORD='...'                 also run an authenticated psql query from a Pod
#   HYBRID_URL=http://localhost:8084     also check /ready and /whoami of the running hybrid app
#
# Exit code: 0 if every executed check passed, 1 otherwise.
set -uo pipefail
VM_IP="${1:-192.168.56.10}"
FAIL=0
pass() { echo "  PASS: $*"; }
fail() { echo "  FAIL: $*"; FAIL=1; }

echo "==> [1/5] Tools and cluster"
for tool in kubectl; do
  command -v "$tool" >/dev/null || { echo "  FAIL: $tool not found"; exit 1; }
done
kubectl get nodes >/dev/null 2>&1 && pass "kubectl can reach the cluster" || { fail "cluster not reachable (minikube status?)"; exit 1; }

echo "==> [2/5] Host -> VM ($VM_IP)"
if ping -c 2 -W 2 "$VM_IP" >/dev/null 2>&1 || ping -n 2 -w 2000 "$VM_IP" >/dev/null 2>&1; then
  pass "host can ping $VM_IP"
else
  fail "host cannot ping $VM_IP (VM off, wrong IP, or host-only network missing; ICMP may also be blocked by ufw)"
fi

echo "==> [3/5] Pod -> VM: pg_isready $VM_IP:5432"
kubectl delete pod pgcheck --ignore-not-found >/dev/null 2>&1
if kubectl run pgcheck --rm -i --restart=Never --image=postgres:16-alpine -- \
     pg_isready -h "$VM_IP" -p 5432 -t 5; then
  pass "Pod reaches PostgreSQL on the VM"
else
  fail "Pod cannot reach $VM_IP:5432 (see stage4-hybrid/README.md Troubleshooting)"
fi

echo "==> [4/5] Pod -> VM: authenticated query"
if [[ -n "${VM_DB_PASSWORD:-}" ]]; then
  kubectl delete pod psqlcheck --ignore-not-found >/dev/null 2>&1
  if kubectl run psqlcheck --rm -i --restart=Never --image=postgres:16-alpine \
       --env="PGPASSWORD=$VM_DB_PASSWORD" -- \
       psql -h "$VM_IP" -U lmuser -d loginmonitor -c "SELECT current_database(), now();"; then
    pass "lmuser can log in from a Pod (pg_hba.conf + password OK)"
  else
    fail "authenticated query failed (pg_hba.conf entry or password)"
  fi
else
  echo "  SKIP: set VM_DB_PASSWORD to run it"
fi

echo "==> [5/5] Hybrid app: /ready and /whoami"
if [[ -n "${HYBRID_URL:-}" ]]; then
  command -v curl >/dev/null || { fail "curl not found"; }
  READY="$(curl -s -m 5 "$HYBRID_URL/ready" || true)"
  WHOAMI="$(curl -s -m 5 "$HYBRID_URL/whoami" || true)"
  echo "  /ready  -> $READY"
  echo "  /whoami -> $WHOAMI"
  [[ "$READY" == *'"ready"'* ]] && pass "/ready says ready" || fail "/ready is not ready"
  [[ "$WHOAMI" == *"\"db_host\":\"$VM_IP\""* || "$WHOAMI" == *"\"db_host\": \"$VM_IP\""* ]] \
    && pass "/whoami db_host is the VM address ($VM_IP)" \
    || fail "/whoami db_host is not $VM_IP (check hybrid-configmap.yaml)"
  [[ "$WHOAMI" == *'loginmonitor-hybrid-'* ]] \
    && pass "/whoami host is a hybrid Pod name" \
    || fail "/whoami host is not a loginmonitor-hybrid Pod (wrong port-forward?)"
else
  echo "  SKIP: set HYBRID_URL (e.g. http://localhost:8084 with the port-forward running)"
fi

echo
if [[ $FAIL -eq 0 ]]; then
  echo "RESULT: all executed checks passed."
else
  echo "RESULT: at least one check failed."
fi
exit $FAIL
