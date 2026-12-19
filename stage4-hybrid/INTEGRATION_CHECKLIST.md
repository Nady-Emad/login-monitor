# Stage 4 (Hybrid) integration checklist

Owner: Mohamed Kamel (integration and measurement lead). Status of every box: **PENDING** until it is run live
and the evidence is saved. Deploy commands are in [`README.md`](README.md); this file is the order of work,
what to verify and what evidence to keep.

Fixed values used below (from the repository, change only if the live setup differs):

| Item | Value | Source |
|------|-------|--------|
| VM host-only IP (DB_HOST) | `192.168.56.10` | `hybrid-configmap.yaml`, `stage1-vm/60-hostonly.yaml` |
| PostgreSQL | port `5432`, DB `loginmonitor`, role `lmuser` | `hybrid-configmap.yaml` |
| pg_hba / ufw allowed network | `ALLOWED_CIDR`, default `192.168.56.0/24` | `stage1-vm/setup_vm.sh` |
| Secret | `loginmonitor-vm-db` (key `DB_PASSWORD`), created with `kubectl`, never committed | `README.md` step 2 |
| Deployment / Service | `loginmonitor-hybrid`, 2 replicas, NodePort `30081` | `hybrid-app-*.yaml` |
| Host URL | `http://localhost:8084` (port-forward) | root `README.md` port plan |

## A. Prerequisites (from other stages)

| # | Check | Command | Depends on | Status |
|---|-------|---------|------------|--------|
| A0 | The VM and minikube run on the **same** laptop, or the minikube host can route to the VM's host-only network. The repo assumes VirtualBox `192.168.56.0/24`. Mohamed's laptop (checked 2026-12-20) has VMware host-only `192.168.78.0/24` and no VirtualBox, and `192.168.56.10` did not answer. If the VM runs on VMware, update `DB_HOST` in `hybrid-configmap.yaml` and `ALLOWED_CIDR` in `setup_vm.sh` to the real values | `ipconfig` (host), `ip -br a` (VM) | Nady Rabie + Mohamed | NEEDS_TEAM_INPUT |
| A1 | VM `lm-vm` running, Stage 1 app ready | `curl -s http://localhost:8081/ready` | Nady Rabie | PENDING |
| A2 | VM has `192.168.56.10` on the host-only adapter | in VM: `ip -br a` | Nady Rabie | PENDING |
| A3 | PostgreSQL listens on the host-only address | in VM: `sudo ss -ltnp \| grep 5432` | Nady Rabie | PENDING |
| A4 | Image `loginmonitor:1.0` built | `docker image ls loginmonitor:1.0` | Esraa | PENDING |
| A5 | minikube running and image loaded | `minikube status; minikube image ls \| grep loginmonitor` | Omar | PENDING |
| A6 | Stage 3 paused to save RAM (optional) | `kubectl scale deployment loginmonitor --replicas=0` | Omar | PENDING |

## B. Network path (do this before deploying)

| # | Check | Command | Pass condition | Status |
|---|-------|---------|----------------|--------|
| B1 | All checks in one go | `bash stage4-hybrid/check_connectivity.sh 192.168.56.10` | `RESULT: all executed checks passed.` | PENDING |
| B2 | Authenticated query from a Pod | `VM_DB_PASSWORD='<typed at the prompt, not saved>' bash stage4-hybrid/check_connectivity.sh 192.168.56.10` | `current_database = loginmonitor` | PENDING |

If B1/B2 fail: Troubleshooting table in `README.md`. If the Pods cannot reach `192.168.56.x` at all (Docker
Desktop on Windows/macOS), use `ALTERNATIVE_k8s_inside_vm.md`, **only after the TA agrees** (Nady Emad).

## C. Deploy

| # | Check | Command | Pass condition | Status |
|---|-------|---------|----------------|--------|
| C1 | Secret exists | `kubectl get secret loginmonitor-vm-db` | listed (do not print its value) | PENDING |
| C2 | Manifests applied | `kubectl apply -f stage4-hybrid/hybrid-configmap.yaml -f stage4-hybrid/hybrid-app-deployment.yaml -f stage4-hybrid/hybrid-app-service.yaml` | 3 objects created/configured | PENDING |
| C3 | Pods ready | `kubectl get pods -l app=loginmonitor-hybrid -o wide` | `2/2` Pods, each `1/1 Running` | PENDING |
| C4 | Port-forward up | `kubectl port-forward svc/loginmonitor-hybrid 8084:80` (own terminal) | `Forwarding from 127.0.0.1:8084` | PENDING |
| C5 | App check | `HYBRID_URL=http://localhost:8084 bash stage4-hybrid/check_connectivity.sh` | steps 3 and 5 PASS | PENDING |

## D. `/whoami` verification notes

`/whoami` (`app/app.py`) returns `host` (the Pod name, from the container hostname), `backend` and, for
PostgreSQL, `db_host` (the `DB_HOST` environment variable from the ConfigMap).

```bash
curl -s http://localhost:8084/whoami ; echo
kubectl get pods -l app=loginmonitor-hybrid -o name
```

Pass when **all three** hold:

1. `"backend": "postgres"` (not `sqlite`).
2. `"db_host": "192.168.56.10"`: the VM address, not `postgres` (Stage 3 Service) or `lm-db` (Stage 2).
3. `"host"` equals one of the Pod names printed by `kubectl get pods` (starts with `loginmonitor-hybrid-`).

Notes for the report and demo:

* `db_host` shows the **configured** address. It proves the configuration; `/ready` = 200 proves the
  database at that address actually answers. Show both.
* With `kubectl port-forward` one Pod is chosen per connection, so repeated `curl` calls often show the same
  Pod. To show both replicas answer, call the Service from inside the cluster:
  `kubectl run curl --rm -i --restart=Never --image=curlimages/curl -- sh -c 'for i in 1 2 3 4 5 6; do curl -s http://loginmonitor-hybrid/whoami; echo; done'`
* `db_host` is exposed for the lab only (comment in `app.py`); the report should say it would not be exposed in production.

## E. DB persistence test (before / after deleting all Pods)

Record every value in the table at the end. Use the same terminal session so the screenshot shows the sequence.

```bash
# E1  generate traffic (synthetic users only)
python3 tests/simulate_logins.py http://localhost:8084 --mode bruteforce --user bob --count 6

# E2  BEFORE: count through the app and directly on the VM
curl -s http://localhost:8084/api/stats ; echo                      # note "total"
ssh -p 2222 student@127.0.0.1 \
  'sudo -u postgres psql -d loginmonitor -c "SELECT count(*) FROM login_attempts;"'
kubectl get pods -l app=loginmonitor-hybrid                          # note the Pod names

# E3  delete ALL application Pods
kubectl delete pods -l app=loginmonitor-hybrid
kubectl get pods -l app=loginmonitor-hybrid -w                       # wait for 2 x 1/1, Ctrl+C

# E4  AFTER: restart the port-forward if it dropped, then count again
kubectl port-forward svc/loginmonitor-hybrid 8084:80                 # own terminal
curl -s http://localhost:8084/api/stats ; echo
ssh -p 2222 student@127.0.0.1 \
  'sudo -u postgres psql -d loginmonitor -c "SELECT count(*) FROM login_attempts;"'
kubectl get pods -l app=loginmonitor-hybrid                          # new Pod names
curl -s http://localhost:8084/api/flagged ; echo                     # bob still flagged
```

| Value | Before | After | Pass condition | Status |
|-------|--------|-------|----------------|--------|
| `/api/stats` total | | | equal | PENDING |
| `psql count(*)` on the VM | | | equal, and equal to `/api/stats` | PENDING |
| Pod names | | | all different | PENDING |
| `bob` in `/api/flagged` | | | present in both (if still within 10 min) | PENDING |

Optional (Table 7 recovery row, hybrid): time E3 with
`time (kubectl delete pods -l app=loginmonitor-hybrid && kubectl rollout status deployment/loginmonitor-hybrid --timeout=180s)`.

Optional (DB-down behaviour): on the VM `sudo systemctl stop postgresql`, observe Pods turn `0/1` and are not
restarted (`/health` still OK, `/ready` 503), then `sudo systemctl start postgresql` and note the time back to `1/1`.

## F. Evidence (required by the member guide)

| # | Screenshot | Must show | Status |
|---|------------|-----------|--------|
| S1 | Hybrid Pods + `/whoami` | `kubectl get pods -l app=loginmonitor-hybrid` with 2 Pods `1/1`, and `curl /whoami` with `db_host` = `192.168.56.10` and a matching Pod name | PENDING |
| S2 | Data survives Pod deletion | `psql count(*)` on the VM **before** and **after** `kubectl delete pods -l app=loginmonitor-hybrid`, same number, new Pod names | PENDING |

Save terminal output as `measurements/results-stage4-<date>.txt` (git-ignored) and screenshots under
`docs/screens/` using the naming in the documentation guide: `stage4-01-whoami.png` (S1), `stage4-02-data-survives.png` (S2). Before committing anything,
check that no password, Secret value or `.env` content is visible.
