<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=200&section=header&text=Login%20Monitor&fontSize=60&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=One%20Service%2C%20Four%20Ways&descAlignY=58&descSize=22" alt="Login Monitor banner" width="100%"/>

<a href="https://github.com/">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=3000&pause=900&color=2DD4BF&center=true&vCenter=true&width=700&lines=Record+every+login+attempt;Show+them+on+a+live+dashboard;Flag+5+failures+in+10+minutes;Deployed+on+VM+%7C+Docker+%7C+Kubernetes+%7C+Hybrid" alt="Typing animation" />
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-gunicorn-000000?style=for-the-badge&logo=flask&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-database-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-containers-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-minikube-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-reverse%20proxy-009639?style=for-the-badge&logo=nginx&logoColor=white)
![VirtualBox](https://img.shields.io/badge/VirtualBox-Ubuntu%20Server-183A61?style=for-the-badge&logo=virtualbox&logoColor=white)

**CET 322 · Introduction to Cloud Computing · Course Project (2026/2027)**
**Elsewedy University of Technology · Faculty of Engineering Technology**
**Track D: Cybersecurity**

</div>

---

## 📑 Table of Contents

- [About](#-about)
- [How It Works](#-how-it-works)
- [Architecture](#-architecture)
- [Four Deployment Models](#-four-deployment-models)
- [Repository Layout](#-repository-layout)
- [Quick Start](#-quick-start)
- [Port Plan](#-port-plan)
- [Application Endpoints](#-application-endpoints)
- [Configuration](#-configuration)
- [Live Demo](#-live-demo)
- [Measurements (Table 7)](#-measurements-table-7)
- [Security Rules](#-security-rules)
- [Verification Checklist](#-verification-checklist)
- [Team and Roles](#-team-and-roles)
- [Project Plan](#-project-plan)
- [Deliverables](#-deliverables)
- [AI Tools Statement](#-ai-tools-statement)

---

## 🎯 About

Failed logins often go unnoticed until it is too late. Repeated failures from one source are the first sign of a password-guessing attack, and a system administrator needs to see every attempt at a glance.

**Login Monitor** is a small service that watches the team's *own* demo application. It is deliberately minimal: the focus of the project is **deployment, operation and measurement**, not extra features.

| | |
|---|---|
| 📝 **Record** | Every attempt is stored with username, source IP, time and result. The password itself is **never stored**. |
| 📊 **Show** | A dashboard that auto-refreshes every 5 seconds, plus a JSON API for scripts and measurements. |
| 🚩 **Flag** | **5 failures in 10 minutes** from one IP address or for one username raises a warning. |

> The application code is **identical** in all four deployment models. Only the database address changes.

---

## ⚙️ How It Works

```mermaid
flowchart LR
    A([Login attempt]) --> B[Check demo user<br/>password compared, then discarded]
    B --> C[(Store attempt<br/>user, IP, time, result)]
    C --> D{5 failures<br/>in 10 minutes?}
    D -- Yes --> E[🚩 Flag IP / username]
    D -- No --> F[Show on dashboard]
    E --> F
```

---

## 🏗 Architecture

Two components that communicate: a **Flask web application** (gunicorn) and **PostgreSQL**.

```mermaid
flowchart LR
    U([🌐 Browser<br/>login page and dashboard]) --> W[Flask web app<br/>gunicorn · login logic · flag rule]
    W <--> P[(PostgreSQL<br/>users and login attempts)]
```

---

## 🚀 Four Deployment Models

One service, deployed four ways. Each stage fixes what the previous one lacks.

| Stage | Model | Setup | What it teaches | Limit |
|:-----:|-------|-------|-----------------|-------|
| **1** | 🖥 **Virtual machine** | Ubuntu Server on VirtualBox, Nginx in front, PostgreSQL on the same VM | A full guest OS, isolated by a hypervisor | Heavy to start and to copy |
| **2** | 📦 **Containers** | Docker image, two containers on one network, data in a volume | One image runs anywhere and starts fast | Scaling and healing stay manual |
| **3** | ☸️ **Kubernetes** | minikube, 2 replicas behind a Service, self-healing, scaling 2 → 4 | Desired state, self-healing, scaling with one command | More moving parts and more memory |
| **4** | 🔀 **Hybrid** | App on Kubernetes, database on the VM | Every technique in the role it suits best | The network path to the database must work |

### Stage 4 design: each technique has a role

```mermaid
flowchart LR
    B([🌐 Browser<br/>localhost:8084]) --> S
    subgraph K8S [☸️ Kubernetes - minikube]
        S{{Service<br/>loginmonitor-hybrid}} --> P1[Pod 1<br/>app image]
        S --> P2[Pod 2<br/>app image]
    end
    subgraph VM [🖥 Virtual machine]
        DB[(PostgreSQL<br/>192.168.56.10:5432)]
    end
    P1 -- DB_HOST --> DB
    P2 -- DB_HOST --> DB
```

The VM keeps the state. The container image packages the app. Kubernetes heals and scales it. The Pods find the database through `DB_HOST`.

---

## 📂 Repository Layout

```
.
├── app/                  Flask application, templates, Dockerfile      (Application developer)
├── stage1-vm/            VM install steps, setup script, Nginx + systemd (VM engineer)
├── stage2-containers/    docker-compose.yml, plain docker script, README (Container engineer)
├── stage3-kubernetes/    Deployment, Service, ConfigMap, PVC, Postgres YAML (Kubernetes engineer)
├── stage4-hybrid/        App on Kubernetes -> database on the VM       (Integration lead)
├── measurements/         measure.py, MEASUREMENT_GUIDE.md, results template (Integration lead)
├── tests/                simulate_logins.py (synthetic traffic, private targets only)
├── docs/                 architecture, report outline, demo script, contributions (Documentation lead)
└── member-guides/        one PDF per team member (tasks + commands + checkpoint questions)
```

---

## ⚡ Quick Start

Run each stage by following its own guide:

| Step | Guide |
|:----:|-------|
| 1️⃣ VM | [`stage1-vm/INSTALL_STEPS.md`](stage1-vm/INSTALL_STEPS.md) |
| 2️⃣ Containers | [`stage2-containers/README.md`](stage2-containers/README.md) |
| 3️⃣ Kubernetes | [`stage3-kubernetes/README.md`](stage3-kubernetes/README.md) |
| 4️⃣ Hybrid | [`stage4-hybrid/README.md`](stage4-hybrid/README.md) |
| 5️⃣ Measurements | [`measurements/MEASUREMENT_GUIDE.md`](measurements/MEASUREMENT_GUIDE.md) |

### 🧪 Quick local run (development only, no PostgreSQL)

```bash
DB_BACKEND=sqlite python3 app/app.py
```

### 🚦 Generate demo traffic

```bash
python3 tests/simulate_logins.py http://localhost:8082 --mode bruteforce --user alice --count 8
```

---

## 🔌 Port Plan

Four different ports, so the four models never clash on one laptop.

| Model | URL on the host | How it is exposed |
|-------|-----------------|-------------------|
| 1. Virtual machine | http://localhost:8081 | VirtualBox NAT rule `8081 -> VM:80` (Nginx) |
| 2. Containers | http://localhost:8082 | `-p 8082:8000` |
| 3. Kubernetes | http://localhost:8083 | `kubectl port-forward svc/loginmonitor 8083:80` |
| 4. Hybrid | http://localhost:8084 | `kubectl port-forward svc/loginmonitor-hybrid 8084:80` |

> **VM host-only address** (database for Stage 4): `192.168.56.10`, PostgreSQL port `5432`.

---

## 🧭 Application Endpoints

| Path | Purpose |
|------|---------|
| `/` and `POST /login` | Login form / API (JSON or form). Every attempt is stored |
| `/dashboard` | Recent attempts, counters, flagged sources (auto-refresh) |
| `/api/attempts` · `/api/flagged` · `/api/stats` | JSON for scripts and measurements |
| `/health` | Liveness: the process is up |
| `/ready` | Readiness: the database answers. Used by Kubernetes probes and `measure.py` |
| `/whoami` | Which instance answered (Pod name in Kubernetes) and which DB host it uses |

---

## 🔧 Configuration

Configuration is done through environment variables:

| Variable | Description |
|----------|-------------|
| `DB_HOST` | Database address (the only value that changes between models) |
| `DB_PORT` | Database port |
| `DB_NAME` | Database name |
| `DB_USER` | Application database user (least privilege) |
| `DB_PASSWORD` | Database password (use `.env` or a Kubernetes Secret) |
| `FAIL_THRESHOLD` | Number of failures that raises a flag (default rule: 5) |
| `WINDOW_MINUTES` | Time window for the rule (default rule: 10) |
| `TRUST_PROXY_HEADERS` | Whether to trust proxy headers for the source IP |
| `DEMO_PASSWORD` | Password for the synthetic demo users |

---

## 🎬 Live Demo

1. Open the login page on `http://localhost:8081` and sign in as a demo user.
2. Send six wrong passwords with our own test script.
3. Watch the dashboard flag the IP address and the username.
4. Check `/ready` and `/whoami`, then count the attempts in PostgreSQL.

```bash
python3 tests/simulate_logins.py http://localhost:8081 --mode bruteforce --user alice --count 6
curl -s http://localhost:8081/api/flagged
```

> The test script refuses any target that is not a loopback or private address.

---

## 📏 Measurements (Table 7)

We measure the trade-offs ourselves instead of quoting them. Five measures, three runs each, median value. No number is copied from the internet, and we state the machine and the definition of every measure.

| Measure | How we measure it (all four models) |
|---------|-------------------------------------|
| ⏱ Time to start the service | From the start command until `/ready` returns 200. Median of 3 runs |
| 💾 Disk space used | VM disk file, image sizes, minikube node disk |
| 🧠 Memory used when idle | `free -m`, `docker stats`, `kubectl top`, after 1 minute idle |
| 💥 Behaviour when stopped | Stop or crash the app, record what we observe and how long recovery takes |
| 🔁 Effort to run four copies | Count the commands and the minutes needed for each model |

Details and the results template: [`measurements/MEASUREMENT_GUIDE.md`](measurements/MEASUREMENT_GUIDE.md).

---

## 🔐 Security Rules

- Only **synthetic demo users** (`alice`, `bob`, `carol`). Passwords typed into the form are checked and **never stored**.
- **No real passwords or keys in Git**: use `.env` (ignored) and `kubectl create secret`.
- `simulate_logins.py` **refuses any target that is not loopback/private**. Test only machines the team owns.
- **Source-IP limitation:** behind `kubectl port-forward` or NodePort the recorded IP is a proxy address, not the real client. This is discussed in the report.
- AI assistants may be used if declared in the report (Section 6) and every member can explain the work.

---

## ✅ Verification Checklist

Before each checkpoint:

- [ ] `curl <URL>/ready` returns `{"status":"ready"}` for the model you are demonstrating
- [ ] 6 failed logins for one user → the dashboard shows the user and IP as flagged
- [ ] Data is still present after the restart/deletion that the stage requires
- [ ] Every member can answer the sample questions in their PDF and in [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)

---

## 👥 Team and Roles

Seven members, seven clear roles. Every member is expected to understand the complete system, not only their own stage.

| Member | Role | Owns |
|--------|------|------|
| **Nady Emad** | 🧭 Team lead | Repository, plan, TA contact |
| **Rahma Mohamed** | 💻 Application developer | Flask code, database, tests |
| **Nady Rabie Mohammed** | 🖥 VM engineer | Stage 1 and the database VM |
| **Esraa Mohamed Samir** | 📦 Container engineer | Stage 2 |
| **Omar Saad Bar** | ☸️ Kubernetes engineer | Stage 3 |
| **Mohamed Kamel** | 🔀 Integration and measurement lead | Stage 4 and Table 7 |
| **Ziad Abdalla Ali** | 📚 Documentation and demo lead | Report, README, diagrams, video |

```mermaid
flowchart LR
    A[Application<br/>Rahma] --> B[Image<br/>Esraa] --> C[Cluster<br/>Omar] --> D[Hybrid + Table 7<br/>Kamel]
    V[VM + database<br/>Nady Rabie] -.-> D
    L[Plan + TA contact<br/>Nady Emad] -.-> A
    Z[README, report, video<br/>Ziad] -.-> D
```

---

## 🗓 Project Plan

Weeks 9 to 14, one checkpoint a week.

| Week | Focus | Milestone |
|:----:|-------|-----------|
| W9 | Team, track, roles, one-page proposal, repository | Proposal approved |
| W10 | Stage 1 (VM) and Stage 2 (containers) in parallel | Checkpoint 1 |
| W11 | Stage 3: minikube, 2 replicas, self-healing, scaling | Checkpoint 2 |
| W12 | Stage 4: hybrid and measurements | Checkpoint 3 |
| W13 | Report, README, backup video, presentation | Submission |
| W14 | Remaining teams present | Final demo |

<details>
<summary><b>⚠️ Risks and how we handle them</b></summary>

| Risk | Plan |
|------|------|
| Kubernetes will not run on a laptop | Ask the TA for a lab machine in Weeks 9 and 10. Fallback: submit the YAML files and a design explanation |
| The cluster cannot reach the VM database | Test it in Week 11. Fix `pg_hba.conf` and the firewall, or run Kubernetes inside the VM, agreed with the TA |
| One member does everything | Each member owns a stage, commits under their own name, and answers questions in the weekly meeting |
| Features creep in | The application is frozen. Only bug fixes while a stage is not working |

</details>

<details>
<summary><b>🙋 Questions every member can answer</b></summary>

- **What is the smallest working version?** A login form, an attempts table and a dashboard that flags 5 failures in 10 minutes.
- **Image versus container?** An image is a read-only template. A container is a running instance of it. The hypervisor runs a whole guest OS.
- **What replaced the deleted Pod?** The ReplicaSet recreated it. The Service sends traffic only to Pods that are ready.
- **Why is the database on a VM?** It is stateful and has its own disk. The Pods find it through `DB_HOST`, with the password in a Secret.

</details>

---

## 📦 Deliverables

| Deliverable | Owner | When |
|-------------|-------|------|
| D1 · Proposal | Nady Emad | Week 9 |
| D3 · Repository | Everyone (Ziad checks it) | Week 13 |
| D4 · Report | Ziad | 8 pages at most |
| D6 · Backup video | Ziad | About 3 minutes |
| D7 · Contributions | Nady Emad, with peer evaluations | Weeks 13 to 14 |
| Live demo | Everyone | Weeks 13 to 14 |

---

## 🤖 AI Tools Statement

AI assistants may be used in this project. Their use is declared in Section 6 of the report, and every team member can explain the work they submit.

---

<div align="center">

**Made with ☕ by the Login Monitor team · Elsewedy University of Technology · 2026/2027**

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:2c5364,50:203a43,100:0f2027&height=100&section=footer" alt="footer" width="100%"/>

</div>
