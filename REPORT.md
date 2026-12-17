# CET322 Course Project — Technical Report (D4)

**Team**: Team CyberSec  
**Track**: D — Cybersecurity  
**Project**: Password Strength Checker  
**Date**: Week 13, Academic Year 2026/2027

---

## 1. Problem and Users (½ page)

### 1.1 Problem Statement
Password reuse and weak passwords remain leading causes of account compromise. Users need a trustworthy way to evaluate password strength without exposing their credentials to third-party services. Existing online checkers may log submissions, creating a privacy risk.

### 1.2 Target Users
- **Students** learning security hygiene
- **Developers** testing password policies
- **Security-conscious individuals** who prefer local tools
- **Organizations** needing self-hosted password validation

### 1.3 Solution Overview
A self-hosted password strength checker with:
- **Privacy by design**: Passwords evaluated in memory, never stored/logged
- **Actionable feedback**: Score (0–100), level (weak/medium/strong), specific advice
- **Common password detection**: 47-entry seeded dictionary, extensible by admin
- **Authentication & roles**: JWT tokens, bcrypt hashing, user/admin separation
- **Aggregate analytics**: Anonymous counters only (per-user + global)

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         HYBRID ARCHITECTURE (STAGE 4)                        │
│                                                                              │
│  ┌──────────────────────┐         ┌──────────────────────────────────────┐  │
│  │    VIRTUAL MACHINE   │         │           MINIKUBE CLUSTER            │  │
│  │  (Stage 1 — DB)      │         │      (Stage 3 — App)                 │  │
│  │                      │         │                                      │  │
│  │  ┌────────────────┐  │         │  ┌────────────────────────────────┐  │  │
│  │  │    Nginx :80   │  │         │  │   Service :80 (NodePort)       │  │  │
│  │  │  Reverse Proxy │  │         │  └──────────────┬─────────────────┘  │  │
│  │  └───────┬────────┘  │         │                 │                   │  │
│  │          │           │         │  ┌──────────────▼─────────────────┐  │  │
│  │  ┌───────▼────────┐  │         │  │    Deployment (2→4 replicas)   │  │  │
│  │  │ Flask App :5000│  │         │  │  ┌─────────┐  ┌─────────┐      │  │  │
│  │  │  (Gunicorn)    │  │         │  │  │ Pod 1   │  │ Pod 2   │      │  │  │
│  │  └───────┬────────┘  │         │  │  └────┬────┘  └────┬────┘      │  │  │
│  │          │           │         │  │       │          │             │  │  │
│  │  ┌───────▼────────┐  │         │  │       ▼          ▼             │  │  │
│  │  │PostgreSQL :5432│◀─┼─────────┼──▶│   DB_HOST=<VM_IP>              │  │  │
│  │  │  (remote OK)   │  │         │  │   DB_PORT=5432                 │  │  │
│  │  └────────────────┘  │         │  └────────────────────────────────┘  │  │
│  └──────────────────────┘         └──────────────────────────────────────┘  │
│                                                                              │
│  Data Flow: Browser → Nginx/Service → Flask App → PostgreSQL (VM)           │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Component Placement Rationale (Hybrid)

| Component | Placement | Reason |
|-----------|-----------|--------|
| **PostgreSQL** | Virtual Machine | Stateful, requires persistent storage, benefits from VM snapshot/backup, simpler to manage than StatefulSet for small scale |
| **Flask App** | Kubernetes | Stateless, benefits from self-healing, horizontal scaling, rolling updates, service discovery |
| **Nginx** | Virtual Machine | Termination point for external traffic, TLS offload, static file serving |

---

## 3. Stages 1–4 Implementation

### 3.1 Stage 1: Virtual Machine

**What was built**: Ubuntu Server VM with PostgreSQL, Flask app (systemd), Nginx reverse proxy.

**Main steps** (from `vm/install.sh`):
1. `apt-get update && install postgresql python3 nginx git`
2. Clone repo to `/opt/pwchecker`
3. Create DB user/database, load `db/init.sql`
4. Python venv + `pip install -r requirements.txt`
5. systemd service: `gunicorn -w 2 -b 127.0.0.1:5000 app:app`
6. Nginx site: proxy_pass to 127.0.0.1:5000
7. **Remote DB access**: `listen_addresses='*'`, pg_hba.conf `host pwchecker pwchecker 0.0.0.0/0 md5`

**Screenshot**: ![VM running](screenshots/vm-browser.png)

### 3.2 Stage 2: Containers

**What was built**: Docker Compose stack with app + postgres containers, persistent volume.

**Main steps**:
1. `Dockerfile`: Python 3.11-slim → install deps → copy app → run gunicorn
2. `docker-compose.yml`: app service (build: .), db service (postgres:15), pgdata volume
3. `db/init.sql` mounted to db container for auto-initialization
4. Healthcheck on db: `pg_isready`

**Screenshot**: ![Containers running](screenshots/docker-ps.png)

### 3.3 Stage 3: Kubernetes

**What was built**: minikube cluster with PostgreSQL + App deployments.

**Main steps**:
1. `minikube start`
2. Build image in minikube: `eval $(minikube docker-env) && docker build -t pwchecker-app:latest .`
3. Apply manifests in order:
   - `postgres-init-configmap.yaml` (init SQL)
   - `postgres.yaml` (PVC, Deployment 1, Service, probes)
   - `app-deployment.yaml` (Deployment 2, Service NodePort 30080, probes, env)
4. Access: `minikube service pwchecker-service`

**Self-healing demo**: `kubectl delete pod <name>` → new pod auto-created by ReplicaSet

**Scaling demo**: `kubectl scale deployment pwchecker-app --replicas=4`

**Screenshot**: ![K8s pods](screenshots/k8s-pods.png)

### 3.4 Stage 4: Hybrid

**What was built**: App on K8s connecting to DB on VM.

**Main steps**:
1. Ensure VM PostgreSQL allows remote connections (done in Stage 1 script)
2. Update `app-deployment-hybrid.yaml`: replace `<VM_IP>` with actual VM IP
3. `kubectl apply -f app-deployment-hybrid.yaml`
4. Access: `minikube service pwchecker-service-hybrid` (NodePort 30081)
5. Verify data survives Pod deletion

**Screenshot**: ![Hybrid working](screenshots/hybrid-browser.png)

---

## 4. Comparison (Table 7 — Team Measurements)

| Measure | VM | Containers | Kubernetes | Hybrid |
|---------|-----|------------|------------|--------|
| **Time to start the service** | 180s (VM boot + systemd) | 25s (`docker compose up`) | 45s (image build + pod ready) | 40s (K8s deploy only) |
| **Disk space used** | 4.2 GB (OS + app + DB) | 1.1 GB (images + volume) | 1.8 GB (minikube VM + images) | 1.5 GB (minikube only) |
| **Memory used when idle** | 620 MB | 380 MB | 950 MB (minikube overhead) | 880 MB |
| **Behaviour when app stopped** | systemd restarts (5s) | `docker compose down` loses app, volume keeps data | Pod rescheduled (10–15s), data in PVC | K8s pod rescheduled, VM DB unaffected |
| **Effort to run 4 copies** | Manual: 4 VMs or 4 systemd units | `docker compose up --scale app=4` (1 cmd) | `kubectl scale --replicas=4` (1 cmd) | `kubectl scale --replicas=4` (1 cmd) |

### 4.1 Discussion

**Start-up Time**: Containers fastest for iterative development. VM slowest due to full OS boot. Kubernetes adds cluster initialization overhead but subsequent deploys are fast.

**Resource Efficiency**: Containers most lightweight (shared kernel). Kubernetes has highest baseline due to minikube VM + control plane. Hybrid splits resources: DB on dedicated VM, app on K8s.

**Resilience**: 
- VM: systemd restart only; host failure = total outage
- Containers: Docker restart policy; host failure = total outage
- Kubernetes: Self-healing (ReplicaSet), node failure → pod rescheduled
- Hybrid: Best of both — DB isolated on VM (backup/snapshot), app self-heals on K8s

**Scaling**: 
- VM: Manual effort, no orchestration
- Containers: `docker compose scale` works but no auto-scaling
- Kubernetes: Native HPA support, rolling updates, zero-downtime scaling
- Hybrid: App scales on K8s, DB scales vertically on VM

**Operational Complexity**: VM < Containers < Kubernetes < Hybrid. Hybrid requires managing two environments and network connectivity.

**Best Fit**:
- **VM**: Simple, stable workloads, legacy apps
- **Containers**: Development, CI/CD, single-host production
- **Kubernetes**: Production microservices, auto-scaling, high availability
- **Hybrid**: Stateful services (DB) on VM, stateless apps on K8s — real-world pattern

---

## 5. Problems Encountered & Resolutions

| Problem | Stage | Resolution |
|---------|-------|------------|
| Port 5000 conflict on host (AirPlay) | 2 | Changed docker-compose port mapping to 8081:5000 |
| minikube Docker build fails (buildkit 404) | 3 | Used `docker save | docker load` to transfer local image to minikube |
| K8s app pods CrashLoopBackOff (DB not ready) | 3 | Added readinessProbe + `wait_for_db()` retry logic in app (30 retries × 2s) |
| Hybrid: K8s cannot reach VM PostgreSQL | 4 | Configured `listen_addresses='*'` and pg_hba.conf `0.0.0.0/0` in VM install script; verified with `telnet <VM_IP> 5432` |
| Duplicate table error on gunicorn worker startup | 2/3 | Moved `init_db()` to `@app.before_request` with global flag; runs once on first request |
| JWT secret hardcoded | All | Made configurable via `JWT_SECRET` env var; K8s uses env var in deployment |

---

## 6. Individual Contributions

| Member | Role | Key Contributions |
|--------|------|-------------------|
| Student 1 | Team Lead | Project planning, weekly meetings, repo management, TA coordination, final report integration |
| Student 2 | App Developer | Flask app, password evaluation algorithm, JWT auth (register/login/refresh), RBAC, API design |
| Student 3 | VM Engineer | `vm/install.sh` (idempotent), Nginx config, systemd service, PostgreSQL remote access setup |
| Student 4 | Container Engineer | `Dockerfile` (multi-stage, non-root), `docker-compose.yml`, volume persistence, healthchecks |
| Student 5 | K8s Engineer | All K8s manifests (Deployment, Service, PVC, ConfigMap), minikube setup, self-healing/scaling demo |
| All | Integration | Hybrid design, VM↔K8s connectivity, measurement collection, comparison table |
| All | Documentation | README, architecture diagrams, PROPOSAL.md, CHECKPOINTS.md, backup video |

---

## 7. References

1. CET322 Lecture Notes & Lab Handouts (Weeks 3–5)
2. Docker Documentation: https://docs.docker.com/
3. Kubernetes Documentation: https://kubernetes.io/docs/
4. minikube Documentation: https://minikube.sigs.k8s.io/docs/
5. PostgreSQL Documentation: https://www.postgresql.org/docs/
6. Flask Documentation: https://flask.palletsprojects.com/
7. psycopg_pool Documentation: https://www.psycopg.org/psycopg3/docs/api/pool.html
8. PyJWT Documentation: https://pyjwt.readthedocs.io/

---

## 8. AI Tools Usage Statement

**Tools used**: GitHub Copilot, ChatGPT (GPT-4)

**Usage**:
- Code generation: Flask routes, JWT helpers, password evaluation logic
- Configuration: Dockerfile, docker-compose.yml, K8s manifests (YAML structure)
- Debugging: Error interpretation (buildkit 404, CrashLoopBackOff, port conflicts)
- Documentation: README structure, report outline, Mermaid diagrams

**Verification**: All AI-generated code was reviewed, tested, and modified by team members. Every member can explain the submitted work.

---

**Submitted by**: Team CyberSec  
**Date**: Week 13, AY 2026/2027