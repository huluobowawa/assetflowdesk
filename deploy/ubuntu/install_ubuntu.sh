#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Please run this script with sudo, for example: sudo bash deploy/ubuntu/install_ubuntu.sh"
  exit 1
fi

apt update
apt install -y python3 python3-venv python3-pip git curl

echo "Ubuntu base dependencies installed."
echo "Suggested next steps:"
echo "1. git clone your repository"
echo "2. cd into the project directory"
echo "3. ensure Python 3.10+ is available"
echo "4. python3 manage.py install"
echo "5. cp system_config.example.json system_config.json"
echo "6. python3 manage.py start"
