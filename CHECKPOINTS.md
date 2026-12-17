# CET322 Course Project — Laboratory Checkpoints (D2)

**Team**: Team CyberSec  
**Track**: D — Cybersecurity  
**Project**: Password Strength Checker

---

## Checkpoint 1 — Week 10: Virtual Machine & Containers

**Date**: _______________  
**TA**: _______________  
**Status**: ☐ Pass  ☐ Needs Revision

### Criteria (from Table 10)
- [ ] Service opens in host browser from the virtual machine (via Nginx on port 80)
- [ ] Two containers run and communicate (app + postgres)
- [ ] Data survives container restart (`docker compose down && docker compose up -d`)

### Evidence
| Item | Screenshot / Command Output |
|------|----------------------------|
| VM: `systemctl status pwchecker nginx postgresql` | |
| VM: Browser at `http://<VM_IP>/` | |
| Containers: `docker compose ps` | |
| Containers: `docker compose logs app` | |
| Persistence: `docker compose down && docker compose up -d` then verify stats | |

### TA Question (random member): "What is the role of the hypervisor? What is the difference between an image and a container?"

**Answer**: _______________________________________________________________

**TA Signature**: _________________________

---

## Checkpoint 2 — Week 11: Kubernetes

**Date**: _______________  
**TA**: _______________  
**Status**: ☐ Pass  ☐ Needs Revision

### Criteria (from Table 10)
- [ ] Two replicas running behind a Service (`kubectl get pods -l app=pwchecker-app`)
- [ ] Deleted Pod is replaced (self-healing)
- [ ] Service exposes application (accessible via `minikube service`)

### Evidence
| Item | Screenshot / Command Output |
|------|----------------------------|
| `kubectl get pods -l app=pwchecker-app` (2 Running) | |
| `kubectl get svc pwchecker-service` | |
| Self-healing: `kubectl delete pod <name>` → `kubectl get pods -w` | |
| Browser via `minikube service pwchecker-service` | |

### TA Question (random member): "What replaced the deleted Pod? What does the Service do?"

**Answer**: _______________________________________________________________

**TA Signature**: _________________________

---

## Checkpoint 3 — Week 12: Hybrid

**Date**: _______________  
**TA**: _______________  
**Status**: ☐ Pass  ☐ Needs Revision

### Criteria (from Table 10)
- [ ] Application on Kubernetes reads/writes database on the virtual machine
- [ ] Data remains after Pods are deleted
- [ ] Diagram explains why each component is placed where it is

### Evidence
| Item | Screenshot / Command Output |
|------|----------------------------|
| Hybrid: `kubectl get pods -l app=pwchecker-app-hybrid` | |
| Hybrid: `minikube service pwchecker-service-hybrid` works | |
| Data survives: `kubectl delete pod -l app=pwchecker-app-hybrid` → new pods connect to VM DB | |
| Architecture diagram (in README/report) | |

### TA Question (random member): "Why is the database on a virtual machine? How does the application find it?"

**Answer**: _______________________________________________________________

**TA Signature**: _________________________

---

## Weekly Effort Tracking

| Week | Member 1 (Lead) | Member 2 (App) | Member 3 (VM) | Member 4 (Container) | Member 5 (K8s) |
|------|-----------------|----------------|---------------|---------------------|----------------|
| 9    | 3h              | 3h             | 3h            | 3h                  | 3h             |
| 10   | 4h              | 4h             | 4h            | 4h                  | 4h             |
| 11   | 4h              | 4h             | 2h            | 2h                  | 6h             |
| 12   | 4h              | 3h             | 3h            | 2h                  | 5h             |
| 13   | 4h              | 4h             | 3h            | 3h                  | 4h             |
| **Total** | **19h**    | **19h**        | **15h**       | **14h**             | **22h**        |

> **Note**: If any member regularly exceeds 6h/week, inform TA per Section 5.1.

---

## Issues Log

| Date | Stage | Issue | Resolution | Resolved By |
|------|-------|-------|------------|-------------|
|      |       |       |            |             |
|      |       |       |            |             |
|      |       |       |            |             |