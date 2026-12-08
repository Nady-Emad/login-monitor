# Accepted alternative for Stage 4: Kubernetes inside the virtual machine

The course allows running the Kubernetes cluster **and** its containers inside the virtual machine.
Agree this choice with the teaching assistant in **Week 11**.

Requirements: give the VM **4 GB RAM and 2+ CPUs** (VirtualBox Settings -> System), 25 GB disk.
Run everything below **inside the VM** as the normal user (not root).

```bash
# Docker, kubectl, minikube
sudo apt-get install -y docker.io conntrack
sudo usermod -aG docker "$USER" && newgrp docker
sudo snap install kubectl --classic
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube

# Build the image and start the cluster
cd ~/login-monitor
docker build -t loginmonitor:1.0 app
minikube start --driver=docker --cpus=2 --memory=2200
minikube image load loginmonitor:1.0
```

Database access: PostgreSQL already runs on this same VM. The Pods reach it through the VM's own
address. Traffic from the minikube Docker network arrives from a `192.168.49.x` address, so allow it:

```bash
echo "host  loginmonitor  lmuser  192.168.49.0/24  scram-sha-256  # loginmonitor-lab" | \
  sudo tee -a "$(ls -d /etc/postgresql/*/main | head -n1)/pg_hba.conf"
sudo systemctl restart postgresql
sudo ufw allow from 192.168.49.0/24 to any port 5432 proto tcp
```

Then follow `README.md` in this folder from step 2, using the VM IP (`192.168.56.10`, or the address printed by
`ip -br a`) as `DB_HOST`. Open the service with `kubectl port-forward` inside the VM, or add a VirtualBox
NAT port-forward rule from host port 8084 to guest port 8084 and run
`kubectl port-forward --address 0.0.0.0 svc/loginmonitor-hybrid 8084:80`.

Diagram note: in this variant the box "Kubernetes" is drawn **inside** the box "Virtual machine".
