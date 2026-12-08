#!/usr/bin/env bash
# Stage 1 - install Login Monitor + PostgreSQL + Nginx on Ubuntu Server.
# Run INSIDE the virtual machine, from the repository root:
#
#   sudo DB_PASSWORD='ChooseLabPassw0rd' bash stage1-vm/setup_vm.sh
#
# DB_PASSWORD: 8+ characters from A-Z a-z 0-9 _ . -   (lab password, never commit it)
# ALLOWED_CIDR (optional): network allowed to reach PostgreSQL port 5432 (needed for Stage 4).
#                          Default is the VirtualBox host-only network 192.168.56.0/24.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "ERROR: run this script with sudo" >&2
  exit 1
fi
: "${DB_PASSWORD:?ERROR: set DB_PASSWORD, e.g. sudo DB_PASSWORD='ChooseLabPassw0rd' bash stage1-vm/setup_vm.sh}"
if [[ ! "$DB_PASSWORD" =~ ^[A-Za-z0-9_.-]{8,}$ ]]; then
  echo "ERROR: DB_PASSWORD must be 8+ characters from A-Z a-z 0-9 _ . -" >&2
  exit 1
fi
ALLOWED_CIDR="${ALLOWED_CIDR:-192.168.56.0/24}"

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR=/opt/loginmonitor

echo "==> [1/7] Installing packages (nginx, postgresql, python3, ufw)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y nginx postgresql python3 python3-venv python3-pip ufw curl

echo "==> [2/7] Creating PostgreSQL role and database"
sudo -u postgres psql -v ON_ERROR_STOP=1 -v pw="$DB_PASSWORD" <<'SQL'
SELECT 'CREATE ROLE lmuser LOGIN'
 WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lmuser') \gexec
ALTER ROLE lmuser PASSWORD :'pw';
SELECT 'CREATE DATABASE loginmonitor OWNER lmuser'
 WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'loginmonitor') \gexec
SQL

echo "==> [3/7] Allowing PostgreSQL connections from $ALLOWED_CIDR (used by Stage 4)"
PG_DIR="$(ls -d /etc/postgresql/*/main | head -n 1)"
echo "listen_addresses = '*'" > "$PG_DIR/conf.d/loginmonitor.conf"
if ! grep -q "loginmonitor-lab" "$PG_DIR/pg_hba.conf"; then
  echo "host  loginmonitor  lmuser  $ALLOWED_CIDR  scram-sha-256  # loginmonitor-lab" >> "$PG_DIR/pg_hba.conf"
fi
systemctl restart postgresql

echo "==> [4/7] Installing the application into $APP_DIR"
id loginmonitor >/dev/null 2>&1 || useradd --system --home "$APP_DIR" --shell /usr/sbin/nologin loginmonitor
mkdir -p "$APP_DIR"
rm -rf "$APP_DIR/app"
cp -r "$REPO_DIR/app" "$APP_DIR/app"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install --quiet -r "$APP_DIR/app/requirements.txt"
chown -R loginmonitor:loginmonitor "$APP_DIR"

cat > /etc/loginmonitor.env <<EOF
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=loginmonitor
DB_USER=lmuser
DB_PASSWORD=$DB_PASSWORD
TRUST_PROXY_HEADERS=1
EOF
chown root:loginmonitor /etc/loginmonitor.env
chmod 640 /etc/loginmonitor.env

echo "==> [5/7] Installing the systemd service"
install -m 644 "$REPO_DIR/stage1-vm/loginmonitor.service" /etc/systemd/system/loginmonitor.service
systemctl daemon-reload
systemctl enable loginmonitor
systemctl restart loginmonitor   # restart so re-running the script also loads new code

echo "==> [6/7] Configuring Nginx as reverse proxy on port 80"
install -m 644 "$REPO_DIR/stage1-vm/nginx-loginmonitor.conf" /etc/nginx/sites-available/loginmonitor
ln -sf /etc/nginx/sites-available/loginmonitor /etc/nginx/sites-enabled/loginmonitor
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

echo "==> [7/7] Firewall: SSH, HTTP, and PostgreSQL only from $ALLOWED_CIDR"
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow from "$ALLOWED_CIDR" to any port 5432 proto tcp
ufw --force enable

echo "==> Waiting for the service to become ready"
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1/ready >/dev/null 2>&1; then
    echo "OK: Login Monitor is ready."
    echo "Inside the VM:  curl http://127.0.0.1/whoami"
    echo "On the host:    http://localhost:8081   (if the NAT port-forward rule is set)"
    exit 0
  fi
  sleep 1
done
echo "WARNING: service not ready after 30 s. Check:  journalctl -u loginmonitor -n 50 --no-pager" >&2
exit 1
