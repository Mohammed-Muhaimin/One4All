#!/bin/bash
# install_service.sh
# Sets up One 4 All to start automatically on boot and configures Bluetooth.

if [ "$EUID" -ne 0 ]
  then echo "Please run as root (sudo bash install_service.sh)"
  exit
fi

APP_DIR=$(pwd)
USERNAME=${SUDO_USER:-pi}

echo "=== Configuring Bluetooth for Auto-Discovery ==="
# Set DiscoverableTimeout to 0 so it never stops broadcasting
sed -i 's/#DiscoverableTimeout = 0/DiscoverableTimeout = 0/g' /etc/bluetooth/main.conf
# Sometimes it's uncommented but a different value, so just in case:
sed -i 's/DiscoverableTimeout = .*/DiscoverableTimeout = 0/g' /etc/bluetooth/main.conf

# Restart bluetooth service to apply changes
systemctl restart bluetooth

# Make it discoverable and pairable right now (it should remember this state)
sudo -u $USERNAME bluetoothctl system-alias "One4All-Pi"
sudo -u $USERNAME bluetoothctl discoverable on
sudo -u $USERNAME bluetoothctl pairable on

echo "=== Creating Systemd Service for One 4 All OS ==="

cat <<EOT > /etc/systemd/system/one4all.service
[Unit]
Description=One 4 All OS Server
After=network.target bluetooth.target

[Service]
Type=simple
User=root
WorkingDirectory=$APP_DIR
# Use the virtual environment's uvicorn
ExecStart=$APP_DIR/venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 80
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOT

echo "=== Enabling and Starting Service ==="
systemctl daemon-reload
systemctl enable one4all.service
systemctl start one4all.service

echo "Done! The One 4 All OS is now running in the background."
echo "It will automatically start every time you plug in the Pi."
echo "You can check the logs anytime using: sudo journalctl -u one4all.service -f"
