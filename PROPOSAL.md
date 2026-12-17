# CET322 Course Project — Proposal (D1)

**Team**: Team CyberSec (5 members)  
**Track**: D — Cybersecurity  
**Project**: Password Strength Checker  
**Date**: Week 9, Academic Year 2026/2027

---

## 1. Problem & Users

**Users**: Students, developers, and security-conscious individuals who need to test password strength without exposing their credentials.

**Problem**: 
- Users reuse weak passwords across services
- Online password checkers may log or store submitted passwords
- No local, privacy-preserving tool with actionable feedback

**Solution**: A self-hosted password strength checker that evaluates passwords entirely in memory, never stores them, and provides instant feedback with a scoring algorithm.

---

## 2. Two Components

| Component | Technology | Responsibility |
|-----------|------------|----------------|
| **Web Application** | Python 3.11, Flask 3, Gunicorn | Password evaluation algorithm, REST API, Web UI, JWT authentication, role-based access |
| **Data Store** | PostgreSQL 15 | Dictionary of common passwords (47 seeded), anonymous aggregate counters (weak/medium/strong per user + global) |

**Communication**: Application → Database over TCP (port 5432)

---

## 3. Architecture Sketch

```
                    FOUR DEPLOYMENT MODELS
════════════════════════════════════════════════════════════════════

STAGE 1: VM                    STAGE 2: CONTAINERS
┌─────────────────┐           ┌─────────────────┐
│   Ubuntu VM     │           │   Docker Host   │
│  ┌───────────┐  │           │ ┌─────┐ ┌─────┐ │
│  │  Nginx    │  │           │ │ App │ │ DB  │ │
│  │  :80      │  │           │ │:5000│ │:5432│ │
│  └─────┬─────┘  │           │ └──┬──┘ └──┬──┘ │
│        │        │           │    │      │    │
│  ┌─────▼─────┐  │           │ ┌──▼──┐ ┌──▼──┐ │
│  │ Flask App │  │           │ │ pgdata vol │ │
│  │  :5000    │  │           │ └───────────┘ │
│  └─────┬─────┘  │           └─────────────────┘
│        │
│  ┌─────▼─────┐  │
│  │PostgreSQL │  │
│  │  :5432    │  │
│  └───────────┘  │
└─────────────────┘

STAGE 3: KUBERNETES            STAGE 4: HYBRID
┌─────────────────┐           ┌─────────────────┐
│    minikube     │           │  VM (DB)        │
│  ┌───────────┐  │           │ ┌─────────────┐ │
│  │ Service   │  │           │ │ PostgreSQL  │ │
│  │ :80/30080 │  │           │ │ :5432       │ │
│  └─────┬─────┘  │           │ └──────┬──────┘ │
│        │        │           │        │        │
│  ┌─────▼─────┐  │           │ ┌──────▼──────┐ │
│  │Deployment │  │           │ │  minikube   │ │
│  │ (2 pods)  │  │           │ │ Service :80 │ │
│  └─────┬─────┘  │           │ │Deployment(2)│ │
└────────┼────────┘           │ └─────────────┘ │
         │                    └─────────────────┘
         │         ┌────────────────────────┐
         └────────▶│  DB_HOST=<VM_IP>       │
                   └────────────────────────┘
```

---

## 4. Team Roles

| Member | Role | Responsibility |
|--------|------|----------------|
| Student 1 | Team Lead | Planning, meetings, repo, TA contact |
| Student 2 | Application Developer | Flask app, password eval, API, JWT auth |
| Student 3 | VM Engineer | Stage 1: `install.sh`, Nginx, systemd, PostgreSQL |
| Student 4 | Container Engineer | Stage 2: Dockerfile, docker-compose, volumes |
| Student 5 | Kubernetes Engineer | Stage 3: K8s manifests, minikube, scaling, self-healing |
| *(Shared)* | Integration Lead | Stage 4: Hybrid, measurements, comparison table |
| *(Shared)* | Documentation Lead | Report, README, diagrams, backup video |

---

## 5. Scope (5 Weeks)

- **Week 9**: Proposal, repo setup, roles assigned ✅
- **Week 10**: Stage 1 (VM) + Stage 2 (Containers) in parallel
- **Week 11**: Stage 3 (Kubernetes) — minikube, Deployment, Service, self-healing, scaling
- **Week 12**: Stage 4 (Hybrid) — VM DB + K8s App, measurements
- **Week 13**: Report, README, video, demo prep, submission

---

## 6. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| minikube won't start on laptop | Medium | High | Use lab machine; fallback: submit YAML + design |
| VM ↔ minikube network issues | Medium | High | Test connectivity Week 11; use bridged adapter |
| Scope creep (adding features) | High | Medium | Stick to 2 components; no new features after Week 10 |
| Uneven workload | Medium | Medium | Weekly check-ins; redistribute tasks |

---

**Approved by TA**: _________________________  **Date**: _______________