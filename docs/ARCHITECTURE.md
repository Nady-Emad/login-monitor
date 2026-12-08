# Architecture

## The four models (same service, same image of the application code)

```mermaid
flowchart LR
  subgraph HOST[Team laptop / lab machine]
    B[Browser]
    subgraph VM[1. VirtualBox VM - Ubuntu Server]
      N[Nginx :80] --> G1[gunicorn + Flask :8000]
      G1 --> PG1[(PostgreSQL :5432)]
    end
    subgraph DK[2. Docker network lmnet]
      A2[lm-app] --> D2[(lm-db + volume lm-pgdata)]
    end
    subgraph K8[3. minikube]
      S3[Service loginmonitor] --> P3a[Pod app 1] & P3b[Pod app 2]
      P3a & P3b --> DB3[(postgres Pod + PVC)]
    end
  end
  B -->|8081| N
  B -->|8082| A2
  B -->|8083 port-forward| S3
```

## Hybrid design (Stage 4)

```mermaid
flowchart LR
  B[Browser :8084] -->|kubectl port-forward| SVC[Service loginmonitor-hybrid]
  subgraph MK[Containers on Kubernetes - minikube]
    SVC --> PA[Pod app 1<br/>image loginmonitor:1.0]
    SVC --> PB[Pod app 2<br/>image loginmonitor:1.0]
  end
  subgraph VMB[Virtual machine - VirtualBox 192.168.56.10]
    PG[(PostgreSQL :5432<br/>stateful data)]
  end
  PA -->|DB_HOST=192.168.56.10| PG
  PB -->|DB_HOST=192.168.56.10| PG
```

Why each component is placed where it is (use this wording in the report, adapt it to your own words):

* **Database on the virtual machine** - it is stateful and long-lived. A VM has its own disk and survives
  Pod deletion; in real clouds databases are often kept on dedicated VMs or managed services.
* **Application packaged as a container image** - small, identical everywhere, starts in seconds.
* **Application on Kubernetes** - stateless, so it can be replicated, healed and scaled with one command;
  the Service load-balances between the Pods.
* **Connection by IP** - the Pods use the VM's address (`DB_HOST`) from a ConfigMap; the password comes from a Secret.

The diagrams are also exported as `docs/diagrams/*.svg` (use them in the report and the presentation).
