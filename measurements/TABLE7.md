# Table 7: comparison of the four deployment models

Status: **structure only, no measured values yet.** Every empty cell is PENDING until it is measured live
with the commands in [`MEASUREMENT_GUIDE.md`](MEASUREMENT_GUIDE.md). No value may be copied from the internet
or from another machine.

How to fill it:

1. Run each measurement 3 times. Save the raw terminal output in `measurements/results-<model>-<date>.txt`
   (git-ignored).
2. Type run 1 to 3 into [`results_raw.csv`](results_raw.csv), then run
   `python3 measurements/fill_medians.py` to compute the medians.
3. Copy the medians into section 2 below and into [`results_template.csv`](results_template.csv).

[`baseline_local_kali_minikube.csv`](baseline_local_kali_minikube.csv) holds early readings from Mohamed's
Kali VM and minikube node. They measure **different objects** (the Kali OS, the minikube node container),
not `lm-vm`, `lm-app`/`lm-db` or the hybrid Pods, so they are **not** Table 7 values.

## 0. Test machine (fill once, PENDING)

| Item | Value |
|------|-------|
| Host CPU (model, cores) | |
| Host RAM | |
| Host OS | |
| VirtualBox version; lm-vm allocated RAM / CPUs / disk | |
| Docker version | |
| minikube version and driver; node CPUs / memory | |
| Date of the runs | |

## 1. Raw runs (3 runs + median)

### 1.1 Time to start the service (seconds)
Definition: from the start command until `/ready` returns HTTP 200.

| Model | Run 1 | Run 2 | Run 3 | Median | Exactly what was timed |
|-------|------:|------:|------:|-------:|------------------------|
| VM | | | | | `VBoxManage startvm lm-vm` (full boot) until `:8081/ready` = 200 |
| Containers | | | | | `docker compose up -d` until `:8082/ready` = 200 |
| Kubernetes | | | | | `kubectl rollout restart` until rollout complete |
| Hybrid | | | | | `kubectl rollout restart deployment/loginmonitor-hybrid` until rollout complete (VM DB already up) |

### 1.2 Disk footprint (MB)
Definition: disk used by everything that model needs to run the service.

| Model | Run 1 | Run 2 | Run 3 | Median | What is included |
|-------|------:|------:|------:|-------:|------------------|
| VM | | | | | `.vdi` file size on the host (and `df -h /` Used inside the VM) |
| Containers | | | | | `loginmonitor:1.0` + `postgres:16-alpine` image sizes |
| Kubernetes | | | | | minikube node disk Used (`minikube ssh -- df -h /`) |
| Hybrid | | | | | VM side + app image + minikube node, with breakdown |

### 1.3 Idle RAM (MB)
Definition: memory used after 1 minute with no requests.

| Model | Run 1 | Run 2 | Run 3 | Median | Source |
|-------|------:|------:|------:|-------:|--------|
| VM | | | | | `free -m` used inside lm-vm (allocated: ___ MB) |
| Containers | | | | | `docker stats` `lm-app` + `lm-db` |
| Kubernetes | | | | | `kubectl top pods` app + postgres (node total: ___ MB) |
| Hybrid | | | | | `kubectl top pods -l app=loginmonitor-hybrid` + VM `free -m` |

### 1.4 Recovery time (seconds) and observed behaviour
Definition: from the failure action until `/ready` returns 200 again (or the Deployment is back to full Ready).

| Model | Failure action | Run 1 | Run 2 | Run 3 | Median | Observed behaviour (write what happened) |
|-------|----------------|------:|------:|------:|-------:|------------------------------------------|
| VM | `sudo pkill -9 -f gunicorn` | | | | | |
| Containers | `docker exec lm-app kill 1` (process exits; restart policy applies) | | | | | |
| Kubernetes | `kubectl delete pod <one>` | | | | | |
| Hybrid | `kubectl delete pods -l app=loginmonitor-hybrid` | | | | | |

Also record (no timing needed): VM `systemctl stop loginmonitor` (502?), `docker stop lm-app` (restarted?),
`kubectl scale --replicas=0` (no endpoints), hybrid with `postgresql` stopped on the VM (Pods `0/1`).

### 1.5 Operational effort for 4 copies
Definition: commands + manual edits, and wall-clock minutes, from the first command until 4 copies answer `/ready`.

| Model | Steps run 1 | Steps run 2 | Steps run 3 | Steps median | Minutes run 1 | Minutes run 2 | Minutes run 3 | Minutes median | Extra RAM / disk |
|-------|---:|---:|---:|---:|---:|---:|---:|---:|------|
| VM | | | | | | | | | |
| Containers | | | | | | | | | |
| Kubernetes | | | | | | | | | |
| Hybrid | | | | | | | | | |

## 2. Table 7 for the report (medians only)

| Measure | VM | Containers | Kubernetes | Hybrid |
|---------|----|------------|------------|--------|
| Time to start the service (s) | PENDING | PENDING | PENDING | PENDING |
| Disk space used (MB) | PENDING | PENDING | PENDING | PENDING |
| Memory used when idle (MB) | PENDING | PENDING | PENDING | PENDING |
| Behaviour when stopped / recovery time (s) | PENDING | PENDING | PENDING | PENDING |
| Effort to run four copies (steps / min) | PENDING | PENDING | PENDING | PENDING |

Machine: see section 0. Definitions: see section 1. Raw output: `measurements/results-*.txt`.
