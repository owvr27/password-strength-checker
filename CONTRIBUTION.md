# CET322 Course Project — Contribution Statement (D7)

**Team**: Team CyberSec  
**Track**: D — Cybersecurity  
**Project**: Password Strength Checker  
**Date**: Week 13, Academic Year 2026/2027

---

## 1. Contribution Table

| Member | Role | Key Deliverables | Estimated Hours | % of Total |
|--------|------|------------------|-----------------|------------|
| Student 1 | Team Lead | Project planning, weekly meetings, GitHub repo management, TA communication, final report integration, demo coordination | 19 | 20% |
| Student 2 | Application Developer | Flask app (`app.py`), password evaluation algorithm, JWT authentication (register/login/refresh/me), role-based access control (user/admin), API design, requirements.txt | 19 | 20% |
| Student 3 | VM Engineer | `vm/install.sh` (idempotent, repeatable), Nginx reverse proxy config (`nginx/pwchecker.conf`), systemd service unit, PostgreSQL remote access configuration for hybrid stage | 15 | 16% |
| Student 4 | Container Engineer | `Dockerfile` (multi-stage, non-root user), `docker-compose.yml` (app + db, volumes, healthchecks), `.dockerignore`, container networking, data persistence verification | 14 | 15% |
| Student 5 | Kubernetes Engineer | All K8s manifests: `app-deployment.yaml`, `app-deployment-hybrid.yaml`, `postgres.yaml`, `postgres-init-configmap.yaml`; minikube setup; self-healing & scaling demonstrations; readiness/liveness probes | 22 | 23% |
| **All Members** | **Integration & Measurement** | Hybrid architecture design, VM↔K8s network connectivity, measurement collection for Table 7, comparison analysis, problem resolution | Shared | 6% |

**Total Team Hours**: ~89 hours

---

## 2. Peer Evaluation (Confidential)

*Each member completes this section privately. Submit separately to TA.*

### Member 1 (Team Lead)
- **Attendance at meetings**: ☐ Always  ☐ Usually  ☐ Sometimes  ☐ Rarely
- **Quality of work**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Communication**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Reliability**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Comments**: _______________________________________________________

### Member 2 (Application Developer)
- **Attendance at meetings**: ☐ Always  ☐ Usually  ☐ Sometimes  ☐ Rarely
- **Quality of work**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Communication**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Reliability**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Comments**: _______________________________________________________

### Member 3 (VM Engineer)
- **Attendance at meetings**: ☐ Always  ☐ Usually  ☐ Sometimes  ☐ Rarely
- **Quality of work**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Communication**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Reliability**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Comments**: _______________________________________________________

### Member 4 (Container Engineer)
- **Attendance at meetings**: ☐ Always  ☐ Usually  ☐ Sometimes  ☐ Rarely
- **Quality of work**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Communication**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Reliability**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Comments**: _______________________________________________________

### Member 5 (Kubernetes Engineer)
- **Attendance at meetings**: ☐ Always  ☐ Usually  ☐ Sometimes  ☐ Rarely
- **Quality of work**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Communication**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Reliability**: ☐ Excellent  ☐ Good  ☐ Adequate  ☐ Needs improvement
- **Comments**: _______________________________________________________

---

## 3. Self-Reflection (Each Member)

**Your Name**: _________________________  
**Your Role**: _________________________

1. **What was your most significant contribution?**
   _________________________________________________________________________

2. **What was the most challenging technical problem you solved?**
   _________________________________________________________________________

3. **What would you do differently next time?**
   _________________________________________________________________________

4. **Rate your overall contribution to the team (1–10)**: _____

5. **Any concerns about team dynamics or workload balance?**
   _________________________________________________________________________

---

## 4. Declaration

We confirm that:
- All work submitted is our own, with external sources acknowledged in REPORT.md
- AI tool usage declared in REPORT.md (Section 8)
- Every team member can explain the submitted work
- No real passwords, keys, or personal data in the repository
- Contribution percentages reflect actual effort

| Member | Signature | Date |
|--------|-----------|------|
| Student 1 (Lead) | _________________________ | _________ |
| Student 2 (App) | _________________________ | _________ |
| Student 3 (VM) | _________________________ | _________ |
| Student 4 (Container) | _________________________ | _________ |
| Student 5 (K8s) | _________________________ | _________ |

---

**Submitted to**: CET322 Teaching Assistant  
**Date**: Week 13, AY 2026/2027