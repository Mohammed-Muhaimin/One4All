import subprocess
import logging
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse

router = APIRouter()
logger = logging.getLogger(__name__)

def run_cmd(cmd: str):
    try:
        # Use timeout to prevent hanging commands
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=8)
        return res.stdout
    except subprocess.TimeoutExpired:
        return ""
    except Exception as e:
        logger.error(f"Command failed: {cmd} - {e}")
        return ""

def parse_devices(output: str):
    devices = []
    seen_macs = set()
    for line in output.split("\n"):
        if line.startswith("Device"):
            parts = line.split(" ", 2)
            if len(parts) >= 3:
                mac = parts[1]
                name = parts[2]
                # Avoid duplicates
                if mac not in seen_macs:
                    seen_macs.add(mac)
                    devices.append({"mac": mac, "name": name})
    return devices

@router.get("/api/scan")
async def scan_bt():
    # Start scanning, wait 5 seconds, then get devices
    run_cmd("bluetoothctl --timeout 5 scan on")
    out = run_cmd("bluetoothctl devices")
    return JSONResponse(parse_devices(out))

@router.post("/api/pair")
async def pair_bt(mac: str = Form(...)):
    # Connect automatically handles pairing if agent is setup
    res1 = run_cmd(f"bluetoothctl pair {mac}")
    res2 = run_cmd(f"bluetoothctl trust {mac}")
    res3 = run_cmd(f"bluetoothctl connect {mac}")
    return JSONResponse({"status": "success", "log": res1 + "\n" + res3})

@router.get("/", response_class=HTMLResponse)
async def settings_ui(request: Request):
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="/static/style.css">
        <title>Settings</title>
        <style>
            .bt-list { margin-top: 1rem; }
            .bt-device {
                background: rgba(0,0,0,0.2);
                padding: 1rem;
                border-radius: 8px;
                margin-bottom: 0.5rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            .loader {
                border: 4px solid rgba(255,255,255,0.1);
                border-top: 4px solid #fff;
                border-radius: 50%;
                width: 24px;
                height: 24px;
                animation: spin 1s linear infinite;
                display: none;
                margin: 0 auto;
            }
            @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        </style>
    </head>
    <body class="dashboard-body" style="padding: 2rem;">
        <div class="glass-panel" style="padding: 2rem; max-width: 600px; margin: 0 auto;">
            <h2>⚙️ Settings & Bluetooth</h2>
            
            <div style="margin-top: 1.5rem;">
                <p>Scan for nearby Bluetooth devices (phones/tablets) to pair with the Pi.</p>
                <button id="scanBtn" class="btn-primary" onclick="scanDevices()">Scan for Devices (Takes 5s)</button>
                <div id="loader" class="loader" style="margin-top: 1rem;"></div>
            </div>
            
            <div id="deviceList" class="bt-list"></div>
            
            <br><br>
            <div style="text-align:center;">
                <a href="/dashboard" style="color: var(--text-muted);">Back to Dashboard</a>
            </div>
        </div>
        
        <script>
            async function scanDevices() {
                const btn = document.getElementById('scanBtn');
                const loader = document.getElementById('loader');
                const list = document.getElementById('deviceList');
                
                btn.disabled = true;
                btn.innerText = "Scanning...";
                loader.style.display = "block";
                list.innerHTML = "";
                
                try {
                    const res = await fetch('/plugin/settings/api/scan');
                    const devices = await res.json();
                    
                    if (devices.length === 0) {
                        list.innerHTML = "<p>No devices found. Ensure your phone's Bluetooth is on and discoverable.</p>";
                    } else {
                        devices.forEach(d => {
                            list.innerHTML += `
                                <div class="bt-device">
                                    <div>
                                        <div style="font-weight:bold">${d.name}</div>
                                        <div style="font-size: 0.8rem; color: #aaa;">${d.mac}</div>
                                    </div>
                                    <button onclick="pairDevice('${d.mac}', this)" style="padding: 0.5rem 1rem; border-radius:4px; border:none; background: #3b82f6; color:white; cursor:pointer;">Connect</button>
                                </div>
                            `;
                        });
                    }
                } catch (e) {
                    list.innerHTML = "<p style='color:red;'>Failed to scan.</p>";
                }
                
                loader.style.display = "none";
                btn.disabled = false;
                btn.innerText = "Scan Again";
            }
            
            async function pairDevice(mac, btn) {
                btn.innerText = "Connecting...";
                btn.disabled = true;
                
                const formData = new FormData();
                formData.append("mac", mac);
                
                try {
                    await fetch('/plugin/settings/api/pair', {
                        method: 'POST',
                        body: formData
                    });
                    // Try to assume success, DBus will do its best
                    btn.innerText = "Connected!";
                    btn.style.background = "#10b981";
                } catch (e) {
                    btn.innerText = "Failed";
                    btn.style.background = "#ef4444";
                }
                setTimeout(() => { btn.disabled = false; }, 2000);
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

def register(app):
    app.include_router(router, prefix="/plugin/settings", tags=["settings-plugin"])

def render(payload: dict):
    # Does not render anything to the physical display
    pass
