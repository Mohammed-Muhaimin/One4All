#!/bin/bash
# Network Setup Script for One 4 All (Raspberry Pi Zero 2 W)
# Run this script with sudo on the Raspberry Pi

if [ "$EUID" -ne 0 ]
  then echo "Please run as root (sudo)"
  exit
fi

echo "Configuring WiFi Client Mode..."
# Prompt for SSID and Password
read -p "Enter Phone Hotspot SSID: " SSID
read -p "Enter Phone Hotspot Password: " PASSWORD

# Configure wpa_supplicant
cat <<EOT >> /etc/wpa_supplicant/wpa_supplicant.conf
network={
    ssid="$SSID"
    psk="$PASSWORD"
    key_mgmt=WPA-PSK
}
EOT
echo "WiFi configured."

echo "Configuring USB Ethernet Gadget (g_ether) for fail-safe SSH..."
# Append dtoverlay=dwc2 to config.txt if not exists
if ! grep -q "dtoverlay=dwc2" /boot/config.txt /boot/firmware/config.txt 2>/dev/null; then
    # In newer Pi OS, it's /boot/firmware/config.txt, fallback to /boot/config.txt
    CONFIG_FILE="/boot/firmware/config.txt"
    if [ ! -f "$CONFIG_FILE" ]; then
        CONFIG_FILE="/boot/config.txt"
    fi
    echo "dtoverlay=dwc2" >> "$CONFIG_FILE"
fi

# Append dwc2 and g_ether to modules if not exists
if ! grep -q "dwc2" /etc/modules; then
    echo "dwc2" >> /etc/modules
fi
if ! grep -q "g_ether" /etc/modules; then
    echo "g_ether" >> /etc/modules
fi

echo "Network setup complete! Please reboot the Raspberry Pi."
