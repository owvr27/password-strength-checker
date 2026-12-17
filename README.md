# Password Strength Checker

A small web service that evaluates the strength of a password **without storing it**.
Built for the CET322 "One Service, Four Ways" course project (Track D - Cybersecurity).

## Problem Statement

**Users**: Students, developers, security-conscious individuals who want to test password strength safely.

**Problem**: Users often reuse weak passwords or don't know what makes a strong password. Existing checkers may store or log passwords, creating security risks.

**Solution**: A password strength checker that:
- Evaluates passwords entirely in memory
- **Never stores, logs, or transmits** the password
- Provides instant feedback with score (0-100), level (weak/medium/strong), and actionable advice
- Uses a local dictionary of common passwords for "known bad" detection
- Stores only anonymous aggregate counters (weak/medium/strong counts)

## Architecture

Two components communicating over a network:

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FOUR DEPLOYMENT MODELS                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  STAGE 1: VIRTUAL MACHINE          STAGE 2: CONTAINERS              │
│  ┌─────────────────────────┐       ┌─────────────────────────┐      │
│  │      Ubuntu VM          │       │     Docker Host         │      │
│  │  ┌───────────────────┐  │       │  ┌───────┐  ┌───────┐  │      │
│  │  │   Nginx :80       │  │       │  │ App   │  │ Postgres│ │      │
│  │  │   ────────────    │  │       │  │ :5000 │  │ :5432  │  │      │
│  │  │   Proxy to :5000  │  │       │  └───┬───┘  └───┬───┘  │      │
│  │  └─────────┬─────────┘  │       │      │        │      │      │
│  │            ▼            │       │      ▼        ▼      │      │
│  │  ┌───────────────────┐  │       │  ┌─────────────────┐ │      │
│  │  │  Flask App :5000  │  │       │  │  pgdata volume  │ │      │
│  │  │  (Gunicorn)       │  │       │  │  (persists DB)  │ │      │
│  │  └─────────┬─────────┘  │       │  └─────────────────┘ │      │
│  │            ▼            │       └─────────────────────────┘      │
│  │  ┌───────────────────┐  │                                        │
│  │  │  PostgreSQL :5432 │  │                                        │
│  │  └───────────────────┘  │                                        │
│  └─────────────────────────┘                                        │
│                                                                      │
│  STAGE 3: KUBERNETES              STAGE 4: HYBRID                   │
│  ┌─────────────────────────┐       ┌─────────────────────────┐      │
│  │      minikube           │       │  VM (DB) + K8s (App)    │      │
│  │  ┌───────────────────┐  │       │  ┌─────────────────┐   │      │
│  │  │  Service :80      │  │       │  │   Ubuntu VM     │   │      │
│  │  └─────────┬─────────┘  │       │  │  PostgreSQL     │   │      │
│  │            ▼            │       │  │  :5432 (remote) │   │      │
│  │  ┌───────────────────┐  │       │  └────────┬────────┘   │      │
│  │  │ Deployment (2)    │  │       │           │            │      │
│  │  │ ┌─────┐ ┌─────┐   │  │       │  ┌────────▼────────┐   │      │
│  │  │ │Pod 1│ │Pod 2│   │  │       │  │   minikube      │   │      │
│  │  │ └─────┘ └─────┘   │  │       │  │  Service :80    │   │      │
│  │  └───────────────────┘  │       │  │  Deployment (2) │   │      │
│  └─────────────────────────┘       │  └─────────────────┘   │      │
│                                    └─────────────────────────┘      │
└─────────────────────────────────────────────────────────────────────┘
```

**Data Flow (Hybrid)**: Browser → Nginx (VM) or K8s Service → Flask App → PostgreSQL (VM)

## Components

| Component | Technology | Purpose |
|-----------|------------|---------|
| Web App | Python 3.11, Flask 3, Gunicorn | Password evaluation, REST API, Web UI |
| Data Store | PostgreSQL 15 | Common password dictionary, aggregate counters |
| Web Server | Nginx | Reverse proxy, static files, TLS termination (prod) |
| Orchestration | Kubernetes (minikube) | Deployment, scaling, self-healing, service discovery |

## Features

- **Password Evaluation**: Length, character classes, special chars, repetition, sequences, common password check
- **JWT Authentication**: Access + refresh tokens, bcrypt password hashing
- **Role-Based Access**: `user` (check passwords, view own stats) / `admin` (manage users, view global stats, manage common password list)
- **Connection Pooling**: psycopg_pool for efficient DB connections
- **Health/Readiness Probes**: `/health` (liveness), `/ready` (DB connectivity)
- **Security**: Passwords never stored/logged, CORS-ready, input validation

---

## Quick Start (Local, No Containers)

```bash
cd app
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# requires a running PostgreSQL with db/init.sql applied
export DB_HOST=localhost DB_PORT=5432 DB_NAME=pwchecker DB_USER=pwchecker DB_PASSWORD=pwchecker
export JWT_SECRET="your-secret-key"
python app.py
# open http://localhost:5000
```

---

## Stage 1 - Virtual Machine

**Goal**: Run the service on an Ubuntu VM with Nginx, accessible from host browser.

### Prerequisites
- VirtualBox (or UTM on Apple Silicon)
- Ubuntu Server 22.04/24.04 ISO

### Steps

```bash
# 1. Create VM in VirtualBox: 2 vCPU, 4 GB RAM, 20 GB disk, Bridged Adapter
# 2. Install Ubuntu Server (minimal, SSH enabled)
# 3. On VM, run the installation script:
git clone https://github.com/owvr27/password-strength-checker.git
cd password-strength-checker
chmod +x vm/install.sh
./vm/install.sh
```

### What the script does
1. Updates packages, installs PostgreSQL, Python, Nginx, git
2. Clones repo to `/opt/pwchecker`
3. Creates DB user/database, loads schema + seed data (`db/init.sql`)
4. Creates Python venv, installs dependencies
5. Creates systemd service (`pwchecker.service`) running Gunicorn on 127.0.0.1:5000
6. Configures Nginx reverse proxy on port 80 (`nginx/pwchecker.conf`)
7. **Enables remote DB access** for hybrid stage: `listen_addresses='*'`, pg_hba.conf rule for 0.0.0.0/0

### Verify
```bash
# On VM
systemctl status pwchecker.service
systemctl status nginx
systemctl status postgresql

# From host browser
open http://<VM_IP>/
```

### Files
- `vm/install.sh` — repeatable, idempotent installation
- `nginx/pwchecker.conf` — Nginx reverse proxy config

---

## Stage 2 - Containers

**Goal**: Run app + database as containers on a Docker network with persistent volume.

### Prerequisites
- Docker Engine (Docker Desktop free for education)

### Run

```bash
docker compose up --build
# open http://localhost:8081
```

### Architecture
- `app` container: builds from `Dockerfile`, runs Gunicorn on port 5000
- `db` container: `postgres:15`, initializes from `db/init.sql`
- `pgdata` volume: persists PostgreSQL data across restarts
- Network: `password-strength-checker_default` (auto-created)

### Verify Data Persistence
```bash
docker compose down
docker compose up -d
# Data (common passwords, stats) still present
```

### Files
- `Dockerfile` — multi-stage: deps → app, runs as non-root
- `docker-compose.yml` — app + db services, healthcheck on DB
- `db/init.sql` — schema + 47 common passwords

---

## Stage 3 - Kubernetes (minikube)

**Goal**: Deploy to local Kubernetes cluster with Deployment (2 replicas), Service, self-healing, scaling.

### Prerequisites
- minikube, kubectl

### Steps

```bash
# 1. Start cluster
minikube start

# 2. Build image inside minikube's Docker daemon
eval $(minikube docker-env)
docker build -t pwchecker-app:latest .

# 3. Apply manifests (order matters: ConfigMap → DB → App)
kubectl apply -f k8s/postgres-init-configmap.yaml
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/app-deployment.yaml

# 4. Access service
minikube service pwchecker-service
# Opens browser at http://127.0.0.1:<nodeport>
```

### Verify Self-Healing
```bash
# Get pod name
kubectl get pods -l app=pwchecker-app

# Delete one pod
kubectl delete pod <pod-name>

# Watch replacement
kubectl get pods -w
# New pod appears, READY 1/1, service continues
```

### Verify Scaling
```bash
# Scale from 2 to 4 replicas
kubectl scale deployment pwchecker-app --replicas=4
kubectl get pods -w
# 4 pods running
```

### Files
- `k8s/postgres-init-configmap.yaml` — init SQL as ConfigMap
- `k8s/postgres.yaml` — PVC, Deployment (1 replica), Service, probes
- `k8s/app-deployment.yaml` — Deployment (2 replicas), Service (NodePort 30080), probes, env vars
- All use `imagePullPolicy: IfNotPresent` for local image

---

## Stage 4 - Hybrid

**Goal**: Database on VM (Stage 1), Application on Kubernetes (Stage 3), connected via VM IP.

### Prerequisites
- Stage 1 VM running with remote DB access enabled (done by `vm/install.sh`)
- Stage 3 minikube cluster running
- Network connectivity: minikube VM → Stage 1 VM on port 5432

### Steps

```bash
# 1. Get VM IP (from host or VM)
VM_IP=$(ip route get 1 | awk '{print $7}')  # On VM
# Or check VirtualBox network settings

# 2. Update hybrid deployment with VM IP
sed "s/<VM_IP>/$VM_IP/g" k8s/app-deployment-hybrid.yaml > /tmp/hybrid.yaml
kubectl apply -f /tmp/hybrid.yaml

# 3. Access hybrid service
minikube service pwchecker-service-hybrid

# 4. Verify data survives Pod deletion
kubectl delete pod -l app=pwchecker-app-hybrid
# New pods start, connect to VM PostgreSQL, data intact
```

### How it works
- `app-deployment-hybrid.yaml` deploys app pods with `DB_HOST=<VM_IP>`
- VM PostgreSQL configured for remote connections (`listen_addresses='*'`, pg_hba.conf allows 0.0.0.0/0)
- No database in cluster — only application pods
- Data persists on VM regardless of K8s pod lifecycle

### Files
- `k8s/app-deployment-hybrid.yaml` — template with `<VM_IP>` placeholder

---

## API Reference

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/` | GET | — | Web UI |
| `/api/check` | POST | User | Evaluate password: `{password, record?}` → `{score, level, feedback[], common}` |
| `/api/auth/register` | POST | — | Register: `{username, password}` → tokens + user |
| `/api/auth/login` | POST | — | Login: `{username, password}` → tokens + user |
| `/api/auth/refresh` | POST | — | Refresh: `{refresh_token}` → new tokens |
| `/api/auth/me` | GET | User | Current user info |
| `/api/user/stats` | GET | User | User's personal check stats |
| `/api/admin/users` | GET | Admin | List all users |
| `/api/admin/users` | POST | Admin | Create user: `{username, password, role?}` |
| `/api/admin/users/<id>` | DELETE | Admin | Delete user |
| `/api/admin/stats` | GET | Admin | Global + per-user stats |
| `/api/admin/common-passwords` | GET | Admin | List common passwords |
| `/api/admin/common-passwords` | POST | Admin | Add: `{passwords: [...]}` |
| `/api/admin/common-passwords/<pw>` | DELETE | Admin | Remove common password |
| `/health` | GET | — | Liveness probe |
| `/ready` | GET | — | Readiness probe (DB check) |

### Example: Check Password
```bash
# Register/login first
TOKEN=$(curl -s -X POST http://localhost:8081/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"Test123!@#"}' | jq -r .access_token)

# Check password (record=true increments stats)
curl -s -H "Authorization: Bearer $TOKEN" \
  -X POST http://localhost:8081/api/check \
  -H "Content-Type: application/json" \
  -d '{"password": "MyStr0ng!Pass", "record": true}'
# {"score":85,"level":"strong","feedback":["Strong password - good job!"],"common":false}
```

### Default Admin
- Username: `admin`
- Password: `admin123` (change in production!)

---

## Comparison Template (Table 7)

Fill in with your team's measurements:

| Measure | VM | Containers | Kubernetes | Hybrid |
|---------|-----|------------|------------|--------|
| Time to start the service | | | | |
| Disk space used | | | | |
| Memory used when idle | | | | |
| Behaviour when the application is stopped | | | | |
| Effort to run four copies of the application | | | | |

### Measurement Guidance

| Metric | How to Measure |
|--------|----------------|
| **Start time** | `time` command: VM boot + service start; `docker compose up`; `kubectl apply` + pod ready; hybrid = K8s deploy |
| **Disk space** | `df -h` (VM); `docker system df`; `kubectl get pvc` + `docker system df` on minikube |
| **Memory (idle)** | `free -h` (VM); `docker stats --no-stream`; `kubectl top pods` |
| **Stop behavior** | `systemctl stop` / `docker stop` / `kubectl delete pod` / `kubectl delete pod` (hybrid) — observe data, recovery |
| **Scale to 4** | Manual (VM); `docker compose up --scale app=4`; `kubectl scale --replicas=4`; `kubectl scale --replicas=4` (hybrid) |

---

## Security Notes

- Passwords evaluated **in memory only** — never written to disk, logs, or database
- Only anonymous aggregate counters stored (weak/medium/strong counts per user + global)
- Common password dictionary seeded at init, manageable by admin
- JWT tokens with short expiry (30 min access, 7 day refresh)
- Bcrypt password hashing (cost factor default)
- Input validation: max 128 chars, string type enforcement
- CORS-ready for production frontend separation
- `.dockerignore` and `.gitignore` exclude secrets, venv, pycache

---

## Repository Structure

```
password-strength-checker/
├── app/
│   ├── app.py              # Flask application (all routes, auth, eval)
│   ├── requirements.txt    # Python dependencies
│   ├── templates/
│   │   └── index.html      # Web UI
│   └── static/
│       └── style.css       # Styling
├── db/
│   └── init.sql            # Schema + seed data
├── nginx/
│   └── pwchecker.conf      # Nginx reverse proxy
├── vm/
│   └── install.sh          # Stage 1: VM installation script
├── k8s/
│   ├── app-deployment.yaml         # Stage 3: K8s app deployment
│   ├── app-deployment-hybrid.yaml  # Stage 4: Hybrid app deployment
│   ├── postgres.yaml               # Stage 3: K8s postgres
│   └── postgres-init-configmap.yaml# Stage 3: Init SQL as ConfigMap
├── docker-compose.yml      # Stage 2: Container orchestration
├── Dockerfile              # Stage 2: App container image
├── .dockerignore
├── .gitignore
└── README.md               # This file
```

---

## Deliverables Checklist (CET322 Project)

| Deliverable | File / Location | Status |
|-------------|-----------------|--------|
| D1 Proposal | `PROPOSAL.md` | ⬜ Add |
| D2 Checkpoints | `CHECKPOINTS.md` | ⬜ Add |
| D3 Git Repository | This repo | ✅ Complete |
| D4 Technical Report | `REPORT.md` | ⬜ Add |
| D5 Final Demo | Presentation slides | ⬜ Prepare |
| D6 Backup Video | `demo.mp4` | ⬜ Record |
| D7 Contribution | `CONTRIBUTION.md` | ⬜ Add |

---

## Team Roles

| Role | Responsibility |
|------|----------------|
| Team Lead | Planning, weekly meetings, repo management, TA contact |
| Application Developer | Flask app, password evaluation, API, JWT auth |
| VM Engineer | Stage 1: `vm/install.sh`, Nginx, systemd, PostgreSQL config |
| Container Engineer | Stage 2: `Dockerfile`, `docker-compose.yml`, volumes |
| Kubernetes Engineer | Stage 3: K8s manifests, minikube, self-healing, scaling |
| Integration Lead | Stage 4: Hybrid design, VM↔K8s connectivity, measurements |
| Documentation Lead | Report, README, diagrams, backup video |

---

## License & Academic Use

This project is for **CET322 Introduction to Cloud Computing** course project (Academic Year 2026/2027).
Track D: Cybersecurity — Password Strength Checker.

All tools used are free: VirtualBox, Docker, minikube, PostgreSQL, Nginx, Git, GitHub, VS Code.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `docker compose up` port 5000 in use | Changed to 8081 in `docker-compose.yml` |
| minikube image not found | Build inside minikube: `eval $(minikube docker-env) && docker build -t pwchecker-app:latest .` |
| Hybrid: connection refused to DB | Verify VM `listen_addresses='*'`, pg_hba.conf allows 0.0.0.0/0, firewall allows 5432 |
| K8s pod `CrashLoopBackOff` | Check logs: `kubectl logs <pod>`, usually DB not ready — readiness probe handles retry |
| JWT secret warning | Set `JWT_SECRET` env var in production (in K8s: use Secret) |

---

## Future Improvements (Out of Scope)

- HTTPS/TLS with cert-manager
- Prometheus metrics + Grafana dashboard
- Rate limiting on `/api/check`
- WebSocket for real-time strength meter
- Multi-language support
- CI/CD pipeline (GitHub Actions)
- Helm charts for K8s deployment