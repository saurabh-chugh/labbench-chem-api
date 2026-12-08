#!/bin/bash
# =============================================================
# EC2 SETUP SCRIPT — Run once on a fresh Amazon Linux instance
# (host: bos1pchemapil01)
# Usage:  chmod +x ec2-setup.sh && ./ec2-setup.sh
# =============================================================

set -e

echo ">>> Updating system packages..."
sudo yum update -y

echo ">>> Installing Python, pip, git, nginx..."
sudo yum install -y python3 python3-pip git nginx

echo ">>> Creating app directory..."
mkdir -p /home/ec2-user/labbench-chem-api
cd /home/ec2-user/labbench-chem-api

echo ">>> Cloning the repo (replace with your actual repo URL)..."
# git clone https://github.com/YOUR_USERNAME/labbench-chem-api.git .

echo ">>> Setting up Python virtual environment..."
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

echo ">>> Environment configuration..."
if [ ! -f .env ]; then cp .env.example .env; fi

echo ">>> Creating systemd service..."
sudo tee /etc/systemd/system/chem-api.service > /dev/null <<EOF
[Unit]
Description=Chemical Lookup Integration API
After=network.target

[Service]
Type=simple
User=ec2-user
WorkingDirectory=/home/ec2-user/labbench-chem-api
EnvironmentFile=/home/ec2-user/labbench-chem-api/.env
ExecStart=/home/ec2-user/labbench-chem-api/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3
Environment=PATH=/home/ec2-user/labbench-chem-api/venv/bin:/usr/bin

[Install]
WantedBy=multi-user.target
EOF

echo ">>> nginx: serve the UI and proxy the API..."
sudo tee /etc/nginx/conf.d/chem.conf > /dev/null <<'EOF'
server {
  listen 80 default_server;
  root /opt/chem-ui;                # place the LabBench UI index.html here
  index index.html;
  location /compounds { proxy_pass http://127.0.0.1:8000; }
  location /lookup    { proxy_pass http://127.0.0.1:8000; }
  location /health    { proxy_pass http://127.0.0.1:8000; }
}
EOF
sudo mkdir -p /opt/chem-ui

echo ">>> Enabling and starting services..."
sudo systemctl daemon-reload
sudo systemctl enable chem-api nginx
sudo systemctl restart chem-api nginx

echo ""
echo "=== DONE ==="
echo "API:       http://127.0.0.1:8000/health (proxied at /health on port 80)"
echo "Status:    sudo systemctl status chem-api"
echo "Logs:      sudo journalctl -u chem-api -f"
echo ""
echo "REMINDER: open port 80 in the EC2 Security Group (or run a Cloudflare Tunnel),"
echo "and copy the LabBench UI index.html to /opt/chem-ui/."
