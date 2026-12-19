# Measurement guide - Table 7 (four deployments)

Rules for honest numbers: run each measurement **3 times**, write the median, state the machine (CPU, RAM, OS),
and write the **definition** you used in the report. Never copy numbers from the internet. Save raw output in
`measurements/results-*.txt` (git-ignored) and paste the summary into `results_template.csv`.

Table 7 structure: [`TABLE7.md`](TABLE7.md). Type the 3 runs into `results_raw.csv`, then `python3 measurements/fill_medians.py`.

`measure.py` helps with timing: `ready URL` (seconds until `/ready` is 200), `down URL` (seconds until `/health`
fails), `probe URL --n 20` (which instance answered).

## 1. Time to start the service

Definition: from the start command until `/ready` answers 200 (the application can reach its database).

| Model | Command (run from the repository root unless noted) |
|-------|------------------------------------------------------|
| VM - full boot | `VBoxManage controlvm lm-vm acpipoweroff; sleep 15; time (VBoxManage startvm lm-vm --type headless && python3 measurements/measure.py ready http://localhost:8081 --timeout 300)` |
| VM - service only (inside the VM) | `time (sudo systemctl restart loginmonitor; until curl -fs http://127.0.0.1/ready >/dev/null; do sleep 0.2; done)` |
| Containers | `cd stage2-containers && docker compose down && time (docker compose up -d && python3 ../measurements/measure.py ready http://localhost:8082)` |
| Kubernetes (rolling restart until Pods Ready) | `time (kubectl rollout restart deployment/loginmonitor && kubectl rollout status deployment/loginmonitor --timeout=180s)` |
| Kubernetes - cold cluster (optional) | `minikube stop; time (minikube start && kubectl rollout status deployment/loginmonitor)` |
| Hybrid | `time (kubectl rollout restart deployment/loginmonitor-hybrid && kubectl rollout status deployment/loginmonitor-hybrid --timeout=180s)` - the VM database keeps running; add the VM boot time if you want the cold figure |

## 2. Disk space used

| Model | Command | What to record |
|-------|---------|----------------|
| VM | host: `ls -lh ~/"VirtualBox VMs"/lm-vm/*.vdi` (Windows PowerShell: `Get-ChildItem "$env:USERPROFILE\VirtualBox VMs\lm-vm\*.vdi"`); VM: `df -h /` | size of the .vdi file and "Used" on `/` |
| Containers | `docker image ls loginmonitor:1.0; docker image ls postgres:16-alpine; docker system df` | image sizes (app + database) |
| Kubernetes | `minikube image ls --format table; minikube ssh -- df -h /` | images loaded in the node and node disk used (the node itself is a container/VM - say so) |
| Hybrid | VM figures (database side) + `docker image ls loginmonitor:1.0` + minikube node figure | add the parts and show the breakdown |

## 3. Memory used when idle

Idle = no requests for 1 minute after start.

| Model | Command | What to record |
|-------|---------|----------------|
| VM | inside the VM: `free -m` (column "used"); `ps -o rss,cmd -C gunicorn,postgres,nginx` | used MB; and the RAM you *allocated* in VirtualBox (e.g. 2048 MB) |
| Containers | `docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}"` | MemUsage of `lm-app` and `lm-db` |
| Kubernetes | `minikube addons enable metrics-server` (wait ~1 min) then `kubectl top pods`; `minikube ssh -- free -m` | per-Pod MiB and the node total |
| Hybrid | `kubectl top pods -l app=loginmonitor-hybrid`; in the VM `free -m` | Pods + VM |

## 4. Behaviour when the application is stopped

Run `python3 measurements/measure.py down URL` in one terminal and the action in another. **Record what you
actually observe** - the "expected" column is what theory predicts, not a result.

| Model | Action | Expected (verify!) |
|-------|--------|--------------------|
| VM | `sudo systemctl stop loginmonitor` | Nginx answers 502 (upstream down); stays down until `start` |
| VM crash | `sudo pkill -9 -f gunicorn` | systemd restarts the service after about 2 s (`Restart=on-failure`) |
| Containers | `docker stop lm-app` | stays down until `docker start lm-app` (manual stop is not restarted) |
| Containers crash | `docker exec lm-app kill 1` (or `docker kill lm-app`) | restart policy `unless-stopped` may restart it - note the result and time |
| Kubernetes | `kubectl delete pod <name>` while running `measure.py probe` | other replica keeps answering; a new Pod replaces the deleted one |
| Kubernetes - all stopped | `kubectl scale deployment loginmonitor --replicas=0` | no endpoints -> service unavailable until scaled up |
| Hybrid | `kubectl delete pods -l app=loginmonitor-hybrid` | new Pods start; data intact because it lives on the VM |
| Hybrid - DB down | on the VM `sudo systemctl stop postgresql` | Pods turn `0/1` (readiness fails) but are not restarted; recover with `start` |

## 5. Effort to run four copies of the application

Effort = number of commands/manual steps + minutes + extra RAM. Count honestly.

| Model | Command(s) | Notes to record |
|-------|------------|-----------------|
| VM | `VBoxManage clonevm lm-vm --name lm-vm2 --register` (x3), then give each clone a unique host-only IP and NAT ports | steps, minutes, 4 x RAM and disk |
| Containers | `for i in 1 2 3 4; do docker run -d --name lm-app$i --network lmnet -p 809$i:8000 -e DB_HOST=lm-db -e DB_NAME=loginmonitor -e DB_USER=lmuser -e DB_PASSWORD="$DB_PASSWORD" loginmonitor:1.0; done` (Compose network is `loginmonitor_lmnet`) | 4 host ports, no load balancer; clean up with `docker rm -f lm-app1 lm-app2 lm-app3 lm-app4` |
| Kubernetes | `kubectl scale deployment loginmonitor --replicas=4` | 1 command, built-in load balancing through the Service |
| Hybrid | `kubectl scale deployment loginmonitor-hybrid --replicas=4` | same as Kubernetes; all copies share the VM database |

Use `python3 measurements/measure.py probe http://localhost:8083 --n 40` to show how requests are spread.
(With `kubectl port-forward` one Pod is chosen per connection, so for a fair spread test from inside the cluster:
`kubectl run curl --rm -i --restart=Never --image=curlimages/curl -- sh -c 'for i in 1 2 3 4 5 6; do curl -s http://loginmonitor/whoami; echo; done'`.)
