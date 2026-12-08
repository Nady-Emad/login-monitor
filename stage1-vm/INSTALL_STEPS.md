# Stage 1 - Virtual machine: repeatable installation steps

Goal: Login Monitor (Flask + gunicorn) behind **Nginx**, with **PostgreSQL** on the same VM,
opening in the host browser at `http://localhost:8081`.

Written for: VirtualBox 7.x, Ubuntu Server 22.04/24.04 LTS (amd64).
Apple-silicon Macs: use UTM with Ubuntu Server ARM64; the steps inside the VM are identical.

## A. Create the VM (on the host)

1. Download the Ubuntu Server ISO (22.04 or 24.04 LTS).
2. VirtualBox -> New: name `lm-vm`, type Linux / Ubuntu (64-bit), **2 GB RAM** (4 GB if you will also
   run Kubernetes inside it), **2 CPUs**, **20 GB** dynamically allocated disk.
3. Install Ubuntu Server (minimal). Tick **Install OpenSSH server**. Create a user (the commands below
   use `student`; replace with yours).
4. Power off the VM, then set the network (GUI: Settings -> Network):
   * **Adapter 1: NAT** - Advanced -> Port Forwarding: `ssh` host `127.0.0.1:2222` -> guest `22`,
     `http` host `127.0.0.1:8081` -> guest `80`.
   * **Adapter 2: Host-only Adapter** (name `vboxnet0` / "VirtualBox Host-Only Ethernet Adapter").

   Same thing with the command line (VM powered off):

   ```bash
   VBoxManage modifyvm lm-vm --nic1 nat
   VBoxManage modifyvm lm-vm --natpf1 "ssh,tcp,127.0.0.1,2222,,22"
   VBoxManage modifyvm lm-vm --natpf1 "http,tcp,127.0.0.1,8081,,80"
   VBoxManage list hostonlyifs          # find the adapter name (often vboxnet0)
   VBoxManage modifyvm lm-vm --nic2 hostonly --hostonlyadapter2 vboxnet0
   ```

## B. Give the VM a fixed IP on the host-only network (needed for Stage 4)

Inside the VM (log in on the VirtualBox console, or `ssh -p 2222 student@127.0.0.1` from the host):

```bash
ip -br a                                   # note the name of the 2nd interface (e.g. enp0s8)
sudo cp ~/login-monitor/stage1-vm/60-hostonly.yaml /etc/netplan/   # after step C.1; edit the interface name inside if different
sudo chmod 600 /etc/netplan/60-hostonly.yaml
sudo netplan apply
ip -br a                                   # expect 192.168.56.10/24 on the 2nd interface
```

If your host-only network is not `192.168.56.0/24`, choose a free address in *your* range and use the
same range for `ALLOWED_CIDR` in step C.2.

## C. Install the service

1. Copy the repository into the VM (from the host, in the folder that contains `login-monitor/`):

   ```bash
   scp -P 2222 -r login-monitor student@127.0.0.1:~/
   ssh -p 2222 student@127.0.0.1
   ```

   (Or `git clone` your team repository inside the VM.)
2. Run the setup script (it installs Nginx, PostgreSQL, the app, the systemd service and the firewall):

   ```bash
   cd ~/login-monitor
   sudo DB_PASSWORD='ChooseLabPassw0rd' bash stage1-vm/setup_vm.sh
   ```

   Use your own lab password. **Never commit it to Git.**

## D. Verify

```bash
curl http://127.0.0.1/ready               # inside the VM -> {"status":"ready",...}
systemctl status loginmonitor --no-pager
systemctl status nginx --no-pager
sudo ss -ltnp | grep -E ':(80|8000|5432)\b'
```

On the host: open `http://localhost:8081`, sign in with `alice` and a wrong password a few times, then
open `http://localhost:8081/dashboard` - the failures appear and the source is flagged after 5.

## E. What the script does (so every member can explain it)

| Step | Component | Why |
|------|-----------|-----|
| 1 | apt packages | Nginx (web server), PostgreSQL (data store), Python 3 + venv (runtime) |
| 2 | PostgreSQL role/db | App uses its own least-privilege account `lmuser`, not `postgres` |
| 3 | `listen_addresses`, `pg_hba.conf` | Lets the Stage 4 Kubernetes Pods reach the database - only from `ALLOWED_CIDR`, only with SCRAM passwords |
| 4 | `/opt/loginmonitor`, venv, `/etc/loginmonitor.env` | App code is isolated from the OS Python; the password lives in a root-owned 640 file |
| 5 | systemd unit | Starts at boot and restarts the app if it crashes |
| 6 | Nginx | Public entry point on port 80; forwards to gunicorn on 127.0.0.1:8000 and sets the client IP header |
| 7 | UFW | Only 22, 80 and (from the host-only network) 5432 are open |

## F. Useful operations

```bash
sudo systemctl restart loginmonitor        # restart the app
journalctl -u loginmonitor -f              # live application log
sudo -u postgres psql -d loginmonitor -c "SELECT count(*) FROM login_attempts;"
sudo tail -f /var/log/nginx/access.log
```
