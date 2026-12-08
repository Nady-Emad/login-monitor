# Final demonstration script (10 minutes + 5 minutes of questions)

Every member presents a segment or answers a question. Rehearse twice. Keep the backup video ready
(Stages 1 and 2 are evidenced by the checkpoints and the video).

| Time | Segment | Presenter (proposed) | What is shown |
|------|---------|----------------------|---------------|
| 1 min | Problem statement | Nady Emad (Team lead) | Users, the problem (failed-login attacks go unnoticed), what the service provides |
| 2 min | Architecture | Ziad Abdalla Ali (Documentation) 1 min, Nady Rabie Mohammed (VM) 1 min | One diagram with the four models and the hybrid design; why the database is on the VM |
| 4 min | Live system | Mohamed Kamel (Integration) 2 min, Omar Saad Bar (Kubernetes) 2 min | Hybrid deployment in operation (`/whoami` shows Pod + VM address), then `kubectl scale ... --replicas=4` |
| 1 min | Self-healing test | Omar deletes the Pod chosen by the TA; Rahma Mohamed shows the data intact | Service keeps answering, new Pod appears, `/api/stats` total unchanged |
| 2 min | Results | Esraa Mohamed Samir (comparison numbers) 1 min, Nady Emad (conclusion) 1 min | Table 7 with the team's own measurements and the main conclusion |

## Pre-demo checklist (10 minutes before)

```bash
VBoxManage list runningvms                                  # lm-vm is running
curl -s http://localhost:8081/ready                         # VM model
minikube status && kubectl get pods                         # cluster up, hybrid Pods 1/1
kubectl port-forward svc/loginmonitor-hybrid 8084:80        # leave running in its own terminal
python3 tests/simulate_logins.py http://localhost:8084 --mode bruteforce --user alice --count 8
```

Open in browser tabs: `http://localhost:8084/dashboard`, the diagram, Table 7.

## Self-healing segment (the TA chooses the Pod without warning)

```bash
kubectl get pods -l app=loginmonitor-hybrid
kubectl delete pod <name-chosen-by-the-TA>
kubectl get pods -l app=loginmonitor-hybrid        # replacement already starting
curl -s http://localhost:8084/api/stats            # "total" unchanged -> data intact
```

Note: if the port-forward was attached to the deleted Pod it drops - restart it
(`kubectl port-forward svc/loginmonitor-hybrid 8084:80`). Mention this honestly; it is a property of port-forward, not of the Service.

## Likely questions - every member should be able to answer

* What is the role of the hypervisor? Difference between an image and a container?
* What replaced the deleted Pod, and what does the Service do?
* Why is the database on a virtual machine? How does the application find it?
* What happens to the data if all application Pods are deleted? If the VM database stops?
* Which numbers in Table 7 surprised you, and why?
