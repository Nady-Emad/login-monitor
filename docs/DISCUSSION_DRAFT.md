# Report section 4: discussion and limitations (DRAFT)

Owner: Mohamed Kamel. For Ziad to merge into the report (D4). Text marked `[PENDING: ...]` must be
replaced by measured medians from `measurements/TABLE7.md`. Delete any sentence the numbers do not support.

## Discussion

**Start time.** The VM has to boot a whole guest OS with its own kernel before gunicorn and PostgreSQL start,
so it is the slowest to reach `/ready` ([PENDING: VM median] s). Containers share the host kernel and only start
processes ([PENDING: containers median] s). Kubernetes and the hybrid are timed as a rolling restart of a running
cluster ([PENDING: k8s / hybrid medians] s): this includes scheduling, image check and the readiness probe
(`initialDelaySeconds: 5`, `periodSeconds: 5`), so it is not a cold start. A cold `minikube start` would be
much slower and must be reported separately if measured.

**Disk.** The VM carries a full OS on its virtual disk ([PENDING] MB). The two container images hold only the
application layers and a minimal Alpine-based PostgreSQL ([PENDING] MB). The Kubernetes figure is dominated by
the minikube node itself ([PENDING] MB), which is the cost of the orchestrator. The hybrid pays for both the VM
and the node ([PENDING] MB).

**Idle memory.** For the VM we distinguish *allocated* RAM (fixed in VirtualBox) from *used* RAM (`free -m`):
the host loses the allocated amount even when the guest is idle. Containers report only what their processes
use. Kubernetes adds the control plane and system Pods on top of our Pods ([PENDING: node total] MB vs
[PENDING: Pods] MB).

**Failure and recovery.** VM: systemd restarts gunicorn after a crash (`Restart=on-failure`) but not after a
manual stop. Containers: the restart policy decides; a manual `docker stop` stays down. Kubernetes: the
ReplicaSet replaces a deleted Pod and the Service keeps sending traffic to the remaining Ready Pod
([PENDING: observed]). Hybrid: deleting **all** app Pods loses no data because PostgreSQL lives on the VM
([PENDING: before/after count]). If the VM database stops, the Pods become `0/1` (readiness) but are not
restarted (liveness still OK), which is the intended split between `/health` and `/ready`.

**Effort for four copies.** VM: clone, then a unique IP and NAT ports per clone ([PENDING] steps,
[PENDING] min, 4x RAM and disk). Containers: one loop, but four host ports and no load balancer
([PENDING]). Kubernetes and hybrid: one `kubectl scale` command with load balancing through the Service
([PENDING]).

**Conclusion.** Each model fits a kind of component: the stateful database on a VM with its own disk and
lifecycle; the stateless application as a container image on Kubernetes, where it is healed and scaled
declaratively. The hybrid combines both, which is how real clouds are built (Kubernetes nodes are VMs, databases
sit on dedicated VMs or managed services). Its price is a network dependency: the Pods must reach the VM
(host-only network, `pg_hba.conf`, firewall), and a VM IP change requires a ConfigMap update and a Pod restart.

## Limitations

* **One laptop, one run of the setup.** All numbers come from a single host ([PENDING: CPU/RAM/OS]); timings
  vary between runs, which is why we report the median of 3.
* **Single-node cluster.** minikube has one node, so we cannot show node failure or rescheduling; minikube
  itself runs inside a container/VM, which adds overhead to the Kubernetes and hybrid figures.
* **Nested virtualisation.** [PENDING: state where Kubernetes ran: on the host, or inside the VM per
  `ALTERNATIVE_k8s_inside_vm.md`]. If inside the VM, the hybrid numbers share the VM's RAM and CPU.
* **Start-time definitions differ.** VM and containers are cold starts; Kubernetes/hybrid are rolling
  restarts. The table states the definition next to each figure.
* **Source IP.** Behind `kubectl port-forward` or NodePort the recorded client IP is a proxy address, so the
  per-IP flag rule sees one source in Stages 3 and 4.
* **`/whoami` shows configuration, not connectivity.** `db_host` is the configured value; `/ready` is the proof
  the database answers.
* **Single database instance.** The VM database is a single point of failure; there is no replication or backup
  in this project.
* **Synthetic data only.** Demo users and passwords are synthetic; results say nothing about production load.
