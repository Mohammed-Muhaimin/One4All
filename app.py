import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Request, Form, Response, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse, HTMLResponse
import uvicorn

from core.display.manager import display_manager
from core.plugins.loader import plugin_loader
from core.bluetooth_monitor import bluetooth_monitor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Draw boot screen
    logger.info("Starting One 4 All OS...")
    display_manager.draw_boot_screen()
    
    # Load Plugins
    plugin_loader.discover_and_load(app)
    
    # Start Bluetooth Monitor
    bluetooth_monitor.start()
    
    yield
    # Shutdown
    logger.info("Shutting down One 4 All OS...")
    bluetooth_monitor.stop()
    display_manager.sleep()

app = FastAPI(title="One 4 All OS", lifespan=lifespan)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

HARDCODED_PASSWORD = "1125"
AUTH_COOKIE_NAME = "one4all_auth"

def verify_auth(request: Request):
    token = request.cookies.get(AUTH_COOKIE_NAME)
    if not token or token != "authenticated":
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return True

@app.get("/")
async def root(request: Request):
    token = request.cookies.get(AUTH_COOKIE_NAME)
    if token == "authenticated":
        return RedirectResponse(url="/dashboard")
    return RedirectResponse(url="/login")

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")

@app.post("/login")
async def login(password: str = Form(...)):
    if password == HARDCODED_PASSWORD:
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key=AUTH_COOKIE_NAME, value="authenticated", httponly=True)
        return response
    return RedirectResponse(url="/login?error=1", status_code=303)

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(AUTH_COOKIE_NAME)
    return response

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request, _: bool = Depends(verify_auth)):
    plugins = plugin_loader.get_all_manifests()
    return templates.TemplateResponse(request=request, name="dashboard.html", context={"plugins": plugins})

# --- API Routes ---
@app.get("/api/plugins")
async def get_plugins(_ = Depends(verify_auth)):
    return plugin_loader.get_all_manifests()

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
