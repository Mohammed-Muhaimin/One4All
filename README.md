<div align="center">

# One4All

**Modular, Phone-Controlled Operating System for Raspberry Pi E-Paper Displays**

![Python](https://img.shields.io/badge/PYTHON-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FASTAPI-WEB_APP-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/RASPBERRY_PI-ZERO_2_W-A22846?style=for-the-badge&logo=raspberrypi&logoColor=white)
![Waveshare](https://img.shields.io/badge/WAVESHARE-2.13%22_EPD_V4-222222?style=for-the-badge&logo=electronicarts&logoColor=white)
<br/>
![Bluetooth](https://img.shields.io/badge/BLUETOOTH-DBUS_/_AVRCP-0082FC?style=for-the-badge&logo=bluetooth&logoColor=white)
![Pillow](https://img.shields.io/badge/PILLOW-1--BIT_RENDERING-334155?style=for-the-badge&logo=python&logoColor=white)

<br/>

[About](#about) • [Key Features](#key-features) • [Architecture](#architecture) • [Project Structure](#project-structure) • [Quickstart](#quickstart) • [API Reference](#api-reference) • [Tech Stack](#tech-stack) • [Support & Contributing](#support-and-contributing)

</div>

---

## About

**One4All** is a lightweight, phone-first operating platform designed to turn a Raspberry Pi and a Waveshare e-paper display into an extensible, remotely managed screen. Rather than locking hardware into a single static dashboard or clock, One4All treats the Raspberry Pi as a dedicated rendering engine controlled entirely from a mobile web browser. Built around **FastAPI**, an auto-discovery **plugin loader**, and **BlueZ DBus** media integration, it provides live browser previews, wireless Bluetooth pairing, album art dithering, and headless boot automation out of the box.

---

## Key Features

### 1. Modular Plugin Architecture
- **Automatic Discovery**: The `PluginLoader` (`core/plugins/loader.py`) scans the `plugins/` directory on startup, reads each `manifest.json`, validates the `register` and `render` interface, and mounts routes dynamically without modifying core application code.
- **Unified Dashboard**: Discovered plugins automatically appear on the mobile-friendly, password-protected web dashboard served via Jinja2 templates.

### 2. Bluetooth Media Display and Remote Control
- **Live Track Monitoring**: `BluetoothMonitor` (`core/bluetooth_monitor.py`) listens to `org.bluez.MediaPlayer1` property change signals over Linux DBus to track title, artist, album, and playback status in real time.
- **Two-Way Playback Control**: Sends `Play`, `Pause`, `Next`, and `Previous` commands directly from the web interface to the connected phone via BlueZ DBus.
- **Album Art Fetching and Dithering**: Retrieves album artwork from the iTunes Search API, caches the current track image to minimize requests, resizes it to the display, and applies Floyd-Steinberg 1-bit dithering for crisp e-paper output.
- **Display Sync Toggle**: Allows enabling or disabling automatic e-paper refreshes from the dashboard without stopping the server.

### 3. Image Viewer with Live 1-Bit Preview
- **Client-Side E-Paper Simulation**: Renders an instant HTML5 canvas preview in the browser using black-and-white thresholding before uploading to the Pi.
- **Aspect-Safe Processing**: Supports rotation selection and uses Pillow `ImageOps.pad` to fit images cleanly onto the `250x122` display without stretching. Static first-frame extraction is handled automatically for GIF uploads.

### 4. Text Display with Dynamic Wrapping and Font Selection
- **Live Resolution Preview**: Provides a `250x122` browser preview box matching the physical e-paper aspect ratio as you type and adjust styling.
- **Pixel-Accurate Word Wrapping**: Uses Pillow `font.getlength()` to wrap paragraphs accurately within horizontal screen margins.
- **Custom Web Fonts**: Automatically downloads and caches `Roboto`, `Courier Prime`, and `Lora` in the background on startup, with fallback to the default PIL font.

### 5. Web-Based Bluetooth Pairing and System Automation
- **Direct Browser Pairing**: The Settings plugin (`plugins/settings/plugin.py`) wraps `bluetoothctl` to scan for nearby devices, pair, trust, and connect phones directly from the web UI.
- **Zero-Touch Boot Screen**: On startup, `DisplayManager` renders the device's local IP address, connection instructions, login password, and a scannable QR code straight onto the e-paper display.
- **Headless Deployment**: Includes `install_service.sh` to register a `systemd` service (`one4all.service`) running on port `80` with `DiscoverableTimeout = 0`, plus `setup_network.sh` for Wi-Fi client mode and USB Ethernet gadget (`g_ether`) fail-safe SSH.

### 6. Cross-Platform Mock Development Mode
- **Hardware-Free Testing**: Automatically detects missing `waveshare_epd` libraries and non-Linux environments (Windows/macOS). Saves rendered output to `mock_display.png` and simulates Bluetooth track changes so plugins can be developed and tested on any workstation.

---

## Architecture

```text
Phone Browser (Mobile Web UI & Live Canvas Previews)
                         |
                         v
            FastAPI Server (app.py)
                         |
    +--------------------+--------------------+
    |                    |                    |
Display Manager    Plugin Loader     Bluetooth Monitor
(Waveshare / Mock) (Auto-Discovery)  (BlueZ DBus / Mock)
    |                    |                    |
    v                    v                    v
2.13" E-Paper      Text / Images /      MediaPlayer1
(250x122 1-bit)    Media / Settings     (Play/Pause/Next/Prev)
```

---

## Project Structure

```text
One4All/
|-- core/
|   |-- display/
|   |   `-- manager.py          # Hardware abstraction, boot QR screen, and mock PNG output
|   |-- plugins/
|   |   `-- loader.py           # Dynamic manifest discovery and plugin registration
|   `-- bluetooth_monitor.py    # BlueZ DBus listener, remote command sender, and mock loop
|-- plugins/
|   |-- images/                 # Image upload, rotation, padding, and 1-bit canvas preview
|   |-- media/                  # Album art fetching, dithering, and playback remote UI
|   |-- settings/               # bluetoothctl device scanning, pairing, trusting, and connecting
|   `-- text/                   # Multi-font pixel wrapping and live 250x122 text preview
|-- static/
|   `-- style.css               # Mobile-first glassmorphism stylesheet
|-- templates/
|   |-- dashboard.html          # Main plugin launcher interface
|   `-- login.html              # Cookie-based authentication screen
|-- app.py                      # FastAPI entrypoint, lifespan hooks, and core routes
|-- install_service.sh          # Bluetooth auto-discovery and systemd service installer
|-- setup_network.sh            # Wi-Fi hotspot and USB Ethernet gadget (g_ether) setup
|-- requirements.txt            # Python package dependencies
`-- README_One4All.md           # Original PRD and TRD specification
```

---

## Quickstart

### Option 1: Local Development (Mock Mode)

Run One4All on Windows, macOS, or Linux without physical e-paper hardware.

```bash
git clone https://github.com/Mohammed-Muhaimin/One4All.git
cd One4All

python -m venv venv
# Linux / macOS
source venv/bin/activate
# Windows (PowerShell)
venv\Scripts\Activate.ps1

pip install -r requirements.txt
python app.py
```

Open `http://localhost:8000` in your browser and sign in with the default password (`1125`). Every render updates `mock_display.png` in the project root.

### Option 2: Raspberry Pi Deployment

```bash
git clone https://github.com/Mohammed-Muhaimin/One4All.git
cd One4All

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Install the Waveshare e-paper driver (`waveshare-epd`) and system Bluetooth libraries (`dbus-python`, `PyGObject`, `bluez`) as needed for your Pi OS environment. Then configure networking and enable automatic startup on boot:

```bash
# Optional: configure phone hotspot Wi-Fi and USB Ethernet gadget SSH
sudo bash setup_network.sh

# Configure persistent Bluetooth discovery and start the systemd service on port 80
sudo bash install_service.sh
```

Monitor service logs at any time:

```bash
sudo journalctl -u one4all.service -f
```

After boot, scan the QR code rendered on the e-paper screen from your phone or navigate to the displayed local IP address.

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/dashboard` | Renders the authenticated plugin dashboard |
| `GET` | `/api/plugins` | Returns JSON manifests for all loaded plugins |
| `POST` | `/plugin/text/render` | Wraps and renders text with selected font and size |
| `POST` | `/plugin/images/render` | Rotates, pads, and renders an uploaded image |
| `GET` | `/plugin/media/state` | Returns current Bluetooth track metadata and display toggle state |
| `GET` | `/plugin/media/art` | Serves the cached album artwork image |
| `POST` | `/plugin/media/action` | Triggers `Play`, `Pause`, `Next`, `Previous`, or display toggle |
| `GET` | `/plugin/settings/api/scan` | Runs a 5-second Bluetooth scan and lists nearby devices |
| `POST` | `/plugin/settings/api/pair` | Pairs, trusts, and connects a Bluetooth device by MAC address |

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, Jinja2, python-multipart |
| **Imaging and Rendering** | Pillow (PIL), qrcode, Floyd-Steinberg dithering, Waveshare `epd2in13_V4` |
| **Bluetooth and System** | BlueZ (`bluetoothctl`), `dbus-python`, PyGObject (`GLib`), `systemd` |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Canvas API |
| **Target Hardware** | Raspberry Pi Zero 2 W, Waveshare 2.13-inch E-Paper Display (V4, `250x122`) |

---

## Roadmap

- Gallery, Notes, Drawing, and QR Generator plugins
- WebSocket event bus for real-time multi-client state updates
- Persistent SQLite storage for settings and uploaded media
- Plugin enable/disable toggles and hot-reload developer mode
- Support for additional Waveshare display sizes and drivers

---

## Support and Contributing

One4All is built around a long-term vision: creating a community-driven, modular platform for e-paper devices that can grow to support any feature over time. Every capability is designed to live as an independent module so that users can freely opt in or opt out of plugins and run only what they need.

If you believe in this idea and want to help make One4All bigger, contributions of all sizes are welcome:

- **Build New Modules**: Create standalone plugins inside `plugins/` for features like weather, calendars, dashboards, RSS feeds, notes, drawing, or system monitors without touching core code.
- **Expand Hardware Support**: Test and submit drivers or layout improvements for additional Waveshare e-paper sizes, refresh modes, and Raspberry Pi models.
- **Improve Core Modularity**: Help evolve the plugin loader with opt-in/opt-out toggles, hot-reloading, configuration panels, and shared storage APIs.
- **Report Bugs and Share Ideas**: Open an issue to suggest new modules, report bugs, or discuss architecture decisions.
- **Spread the Word**: Star the repository and share One4All with makers, developers, and Raspberry Pi enthusiasts who want an open, extensible e-paper OS.

To contribute, fork the repository, create a feature branch, test your changes in mock mode or on hardware, and open a pull request.

---

## License

This project is open source. See the repository for details.
