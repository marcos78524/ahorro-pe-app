#!/usr/bin/env bash
# Prepara un VPS Ubuntu 24.04 recién creado. Ejecutar como root:  bash deploy/setup-vps.sh
set -euo pipefail

# 1. Actualizaciones de seguridad automáticas
apt-get update && apt-get -y upgrade
apt-get install -y ca-certificates curl git ufw unattended-upgrades fail2ban
dpkg-reconfigure -f noninteractive unattended-upgrades

# 2. Docker (repositorio oficial)
if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com | sh
fi

# 3. Firewall: solo SSH, HTTP y HTTPS
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# 4. Memoria swap de 2 GB (evita caídas al compilar la web en servidores de 2–4 GB)
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

timedatectl set-timezone America/Lima
echo "Listo. Docker $(docker --version)"
