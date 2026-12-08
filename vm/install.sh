#!/usr/bin/env bash
# Stage 1 - Virtual machine installation steps (Ubuntu Server)
# Run as a user with sudo. Repeatable: re-running is safe.
set -euo pipefail

echo "==> Updating packages"
sudo apt-get update -y

echo "==> Installing PostgreSQL, Python, Nginx, git"
sudo apt-get install -y postgresql postgresql-contrib python3 python3-pip python3-venv nginx git

echo "==> Cloning / updating application"
if [ ! -d /opt/pwchecker ]; then
    sudo git clone https://github.com/YOUR_ORG/password-strength-checker.git /opt/pwchecker
fi
sudo chown -R "$USER":"$USER" /opt/pwchecker

echo "==> Creating database user and database"
sudo -u postgres psql -v ON_ERROR_STOP=1 <<'SQL'
DO $$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'pwchecker') THEN
      CREATE ROLE pwchecker LOGIN PASSWORD 'pwchecker';
   END IF;
END
$$;
SELECT 'CREATE DATABASE pwchecker OWNER pwchecker'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'pwchecker')\gexec
SQL

echo "==> Loading schema + seed data"
sudo -u postgres psql -d pwchecker -f /opt/pwchecker/db/init.sql
sudo -u postgres psql -d pwchecker -c "GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO pwchecker;" >/dev/null

echo "==> Python virtualenv"
cd /opt/pwchecker/app
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

echo "==> Configure environment"
cat > /opt/pwchecker/.env <<'EOF'
DB_HOST=localhost
DB_PORT=5432
DB_NAME=pwchecker
DB_USER=pwchecker
DB_PASSWORD=pwchecker
PORT=5000
EOF

echo "==> systemd service"
sudo tee /etc/systemd/system/pwchecker.service >/dev/null <<'UNIT'
[Unit]
Description=Password Strength Checker
After=network.target postgresql.service

[Service]
User=www-data
WorkingDirectory=/opt/pwchecker/app
EnvironmentFile=/opt/pwchecker/.env
ExecStart=/opt/pwchecker/app/venv/bin/gunicorn -w 2 -b 127.0.0.1:5000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now pwchecker.service

echo "==> Nginx site"
sudo cp /opt/pwchecker/nginx/pwchecker.conf /etc/nginx/sites-available/pwchecker
sudo ln -sf /etc/nginx/sites-available/pwchecker /etc/nginx/sites-enabled/pwchecker
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

echo "==> Enabling remote DB access (for the hybrid stage)"
PGCONF=$(ls /etc/postgresql/*/main/postgresql.conf 2>/dev/null | head -1)
PGHBA=$(ls /etc/postgresql/*/main/pg_hba.conf 2>/dev/null | head -1)
if [ -n "$PGCONF" ]; then
    sudo sed -i "s/^#*listen_addresses.*/listen_addresses = '*'/" "$PGCONF"
    grep -q "^listen_addresses" "$PGCONF" || echo "listen_addresses = '*'" | sudo tee -a "$PGCONF" >/dev/null
fi
if [ -n "$PGHBA" ] && ! grep -q "0.0.0.0/0" "$PGHBA"; then
    echo "host pwchecker pwchecker 0.0.0.0/0 md5" | sudo tee -a "$PGHBA" >/dev/null
fi
sudo systemctl restart postgresql

echo "==> Done. Open http://<VM_IP>/ in the host browser."
echo "    Database listens on 0.0.0.0:5432 for the hybrid stage."
echo "install steps recorded"
