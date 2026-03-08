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
echo "3. python3 -m venv .venv"
echo "4. source .venv/bin/activate"
echo "5. pip install -r requirements.txt"
