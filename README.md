# Password Strength Checker

A small web service that evaluates the strength of a password **without storing it**.
Built for the CET322 "One Service, Four Ways" course project (Track D - Cybersecurity).

Two components:
1. **Web application** (Python/Flask + Gunicorn) - evaluates passwords and serves the UI.
2. **Data store** (PostgreSQL) - holds a dictionary of common passwords and anonymous aggregate counters only. Passwords are never persisted.

## Quick start (local, no containers)

```bash
cd app
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# requires a running PostgreSQL with db/init.sql applied
export DB_HOST=localhost DB_PORT=5432 DB_NAME=pwchecker DB_USER=pwchecker DB_PASSWORD=pwchecker
python app.py
# open http://localhost:5000
```

## Stage 1 - Virtual machine

See `vm/install.sh` for the repeatable installation steps (Ubuntu Server + PostgreSQL + Nginx).
Nginx config: `nginx/pwchecker.conf`.

## Stage 2 - Containers

```bash
docker compose up --build
# open http://localhost:5000
```

Data persists in the `pgdata` volume across container restarts.

## Stage 3 - Kubernetes (minikube)

```bash
minikube start
# build image inside minikube
eval $(minikube docker-env)
docker build -t pwchecker-app:latest .
# apply manifests
kubectl apply -f k8s/postgres-init-configmap.yaml
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/app-deployment.yaml
# access
minikube service pwchecker-service
```

Self-healing: `kubectl delete pod <pod-name>` then watch replacement.
Scaling: `kubectl scale deployment pwchecker-app --replicas=4`.

## Stage 4 - Hybrid

Database stays on the VM from Stage 1; application runs on Kubernetes and connects via the VM IP.

1. On the VM, allow remote DB connections (set `listen_addresses='*'` in postgresql.conf and add a `host` rule in pg_hba.conf), restart PostgreSQL.
2. Edit `k8s/app-deployment-hybrid.yaml` replacing `<VM_IP>` with the VM's IP.
3. `kubectl apply -f k8s/app-deployment-hybrid.yaml`
4. Verify data survives Pod deletion.

## API

- `GET /` - web UI
- `POST /api/check` body `{ "password": "...", "record": true }` -> evaluates and (only when `record` is true) increments the aggregate counter. Live typing previews with `record: false`/omitted.
- `GET /api/stats` -> aggregate counters
- `GET /health`, `GET /ready`

## Comparison template (Table 7)

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| Time to start the service | | | | |
| Disk space used | | | | |
| Memory used when idle | | | | |
| Behaviour when the application is stopped | | | | |
| Effort to run four copies of the application | | | | |

## Security notes

- Passwords are evaluated in memory and are never stored or logged.
- Only anonymised strength levels are counted.
- Do not commit real passwords or keys.
