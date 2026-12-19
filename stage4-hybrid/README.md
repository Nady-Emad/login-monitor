# Stage 4 - Hybrid: VM + containers + Kubernetes

| Technique | Role in the hybrid design |
|-----------|---------------------------|
| Virtual machine | Runs PostgreSQL (the Stage 1 VM, address `192.168.56.10`) - a stateful, long-lived component |
| Containers | The application image `loginmonitor:1.0` built in Stage 2 |
| Kubernetes | Runs the application as Deployment `loginmonitor-hybrid` (2 replicas) + Service (NodePort 30081) and heals/scales it |

No new application code: only `DB_HOST` and the password change.
Host URL used in this guide: **http://localhost:8084** (via `kubectl port-forward`).
Step-by-step checklist, `/whoami` checks and the before/after persistence test: [`INTEGRATION_CHECKLIST.md`](INTEGRATION_CHECKLIST.md).

## 0. Prerequisites

* Stage 1 VM is running and `curl http://localhost:8081/ready` works (the VM database is fine).
* minikube is running and the image is loaded (`minikube image ls | grep loginmonitor`).
* You know the VM IP: inside the VM run `ip -br a`. Edit `hybrid-configmap.yaml` if it is not `192.168.56.10`.

## 1. Test the network path first (do this in Week 11)

```bash
bash stage4-hybrid/check_connectivity.sh 192.168.56.10
```

Expected: `192.168.56.10:5432 - accepting connections`. If not, see Troubleshooting below.

## 2. Deploy

```bash
export VM_DB_PASSWORD='the-password-you-gave-setup_vm.sh'
kubectl create secret generic loginmonitor-vm-db --from-literal=DB_PASSWORD="$VM_DB_PASSWORD"
kubectl apply -f stage4-hybrid/hybrid-configmap.yaml \
              -f stage4-hybrid/hybrid-app-deployment.yaml \
              -f stage4-hybrid/hybrid-app-service.yaml
kubectl get pods -l app=loginmonitor-hybrid -w
kubectl port-forward svc/loginmonitor-hybrid 8084:80
curl -s http://localhost:8084/whoami          # shows the Pod name AND "db_host": the VM address
```

(Optional, saves memory: `kubectl scale deployment loginmonitor --replicas=0` to pause the Stage 3 app.)

## 3. Prove the data lives on the VM (required)

```bash
python3 tests/simulate_logins.py http://localhost:8084 --mode bruteforce --user bob --count 6
curl -s http://localhost:8084/api/stats                           # note "total"
# On the VM (ssh -p 2222 student@127.0.0.1):
sudo -u postgres psql -d loginmonitor -c "SELECT count(*) FROM login_attempts;"   # same number
kubectl delete pods -l app=loginmonitor-hybrid                    # delete ALL application Pods
kubectl get pods -l app=loginmonitor-hybrid -w                    # new Pods come up
# restart the port-forward if it stopped, then:
curl -s http://localhost:8084/api/stats                           # same "total": data survived
```

## Troubleshooting

| Symptom | Likely cause and fix |
|---------|----------------------|
| `no response` / timeout in check_connectivity | Wrong VM IP, VM off, or the host cannot route to the host-only network. Check `ip -br a` in the VM and `ping 192.168.56.10` from the host. |
| `rejecting connections` / `no pg_hba.conf entry` | The Pod traffic arrives from an address outside `ALLOWED_CIDR`. In the VM: `sudo tail /var/log/postgresql/*.log` shows the source address; add it to `pg_hba.conf` and `sudo systemctl restart postgresql`. |
| Password authentication failed | The secret `loginmonitor-vm-db` holds a different password than the VM role. Delete and recreate it, then `kubectl rollout restart deployment/loginmonitor-hybrid`. |
| Pods stay `0/1 Running` | Readiness fails because `/ready` cannot reach the DB: `kubectl logs deploy/loginmonitor-hybrid`. |
| `ErrImagePull` / `ImagePullBackOff` | Image not loaded into minikube: `minikube image load loginmonitor:1.0`. |
| Docker Desktop on Windows/macOS cannot reach the host-only network | Use the accepted alternative: `ALTERNATIVE_k8s_inside_vm.md` (agree it with the teaching assistant in Week 11). |
