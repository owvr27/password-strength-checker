# Backup Video (D6)

This directory should contain the 3-minute screen recording demonstrating the service under all four deployment models.

## Recording Checklist

- [ ] **Stage 1 (VM)**: Show browser opening `http://<VM_IP>/`, password check, stats
- [ ] **Stage 2 (Containers)**: `docker compose up`, browser at `http://localhost:8081/`, password check
- [ ] **Stage 3 (Kubernetes)**: `minikube service`, browser, `kubectl delete pod` (self-healing), `kubectl scale --replicas=4`
- [ ] **Stage 4 (Hybrid)**: Show VM IP, `kubectl apply -f hybrid.yaml`, `minikube service hybrid`, delete pods, verify data persists

## Recording Tips

- Use OBS Studio, QuickTime, or `ffmpeg` for screen capture
- Target ~45 seconds per stage
- Show terminal commands + browser interaction
- Narrate what you're doing
- Keep under 3 minutes total
- Export as MP4 (H.264, 1080p or 720p)

## File Naming

```
demo.mp4
```

Place the final video in the repository root or link from cloud storage (Google Drive, OneDrive) in this file.