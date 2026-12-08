# Stage 3 - Kubernetes (minikube)

Application: Deployment `loginmonitor` (2 replicas) + Service `loginmonitor` (NodePort 30080).
Database inside the cluster: Deployment `postgres` + PVC `postgres-pvc` + Service `postgres`.
Host URL used in this guide: **http://localhost:8083** (via `kubectl port-forward`).

## 1. Start the cluster and load the image

```bash
minikube start --driver=docker --cpus=2 --memory=2200
kubectl get nodes
docker build -t loginmonitor:1.0 app                   # skip if the image from Stage 2 exists
minikube image load loginmonitor:1.0
minikube image ls | grep loginmonitor
```

## 2. Create the secret (never commit the password) and apply the manifests

```bash
export DB_PASSWORD='ChooseLabPassw0rd'
kubectl create secret generic loginmonitor-db --from-literal=DB_PASSWORD="$DB_PASSWORD"
kubectl apply -f stage3-kubernetes/postgres-pvc.yaml \
              -f stage3-kubernetes/postgres-deployment.yaml \
              -f stage3-kubernetes/postgres-service.yaml \
              -f stage3-kubernetes/app-configmap.yaml \
              -f stage3-kubernetes/app-deployment.yaml \
              -f stage3-kubernetes/app-service.yaml
kubectl get pods -o wide -w          # wait until 1 postgres + 2 loginmonitor Pods are Running 1/1 (Ctrl+C)
```

## 3. Open the service

```bash
kubectl port-forward svc/loginmonitor 8083:80        # leave running; browse http://localhost:8083
# alternative: minikube service loginmonitor --url
```

## 4. Self-healing (required)

```bash
kubectl get pods -l app=loginmonitor
kubectl delete pod <one-pod-name>
kubectl get pods -l app=loginmonitor -w              # a replacement appears with a new name
kubectl describe deployment loginmonitor | grep -i -E "replicas|events" -A3
```

## 5. Scaling 2 -> 4 with one command (required)

```bash
kubectl scale deployment loginmonitor --replicas=4
kubectl get pods -l app=loginmonitor
kubectl scale deployment loginmonitor --replicas=2   # back to two
```

## 6. Useful extras

```bash
kubectl logs deploy/loginmonitor --all-containers --prefix=true
kubectl get svc,endpoints loginmonitor
kubectl rollout restart deployment/loginmonitor
kubectl top pods                                     # needs: minikube addons enable metrics-server
minikube stop            # pause the cluster         |   minikube delete   # remove everything
```

Note: the app records the *source IP it sees*. Through `kubectl port-forward` and NodePort that is a
cluster/proxy address, not the real client - mention this limitation in the report.
