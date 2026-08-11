import io
import urllib.parse
import requests
import logging
import threading
import time
from PIL import Image, ImageDraw
from fastapi import APIRouter, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse, JSONResponse
from core.display.manager import display_manager
from core.bluetooth_monitor import bluetooth_monitor

logger = logging.getLogger(__name__)
router = APIRouter()

# Simple cache so we don't spam iTunes API for the same song
_current_song_key = None
_current_art_image = None

# Global state to toggle e-paper updates
display_enabled = True

def fetch_album_art(title, artist):
    """Fetches album art from iTunes Search API."""
    query = f"{title} {artist}".strip()
    if not query:
        return None
        
    url = f"https://itunes.apple.com/search?term={urllib.parse.quote(query)}&entity=song&limit=1"
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        if data["resultCount"] > 0:
            art_url = data["results"][0].get("artworkUrl100", "")
            if art_url:
                # Ask for 400x400 instead of 100x100
                art_url = art_url.replace("100x100bb", "400x400bb")
                img_resp = requests.get(art_url, timeout=5)
                img_resp.raise_for_status()
                return Image.open(io.BytesIO(img_resp.content))
    except Exception as e:
        logger.error(f"Failed to fetch album art: {e}")
    return None

def draw_media_screen(track_info):
    global _current_song_key, _current_art_image
    
    if not display_enabled:
        return
        
    title = track_info.get("title", "") or "Unknown Title"
    artist = track_info.get("artist", "") or "Unknown Artist"
    player = track_info.get("player", "") or "Bluetooth"
    
    song_key = f"{title}-{artist}"
    
    display_manager.init_display()
    # Create a portrait canvas (122x250)
    out_img = Image.new('1', (122, 250), 255)
    
    # 1. Handle Album Art
    art_img = None
    if song_key != _current_song_key:
        _current_song_key = song_key
        _current_art_image = fetch_album_art(title, artist)
        
    art_img = _current_art_image
    
    if art_img:
        # Resize art to fit height (122px) and convert to 1-bit dithered
        # E-paper looks best with Floyd-Steinberg dithering for images
        art_img = art_img.resize((122, 122))
        art_img = art_img.convert('1', dither=Image.FLOYDSTEINBERG)
        out_img.paste(art_img, (0, 0))
    else:
        # Draw a placeholder square
        draw = ImageDraw.Draw(out_img)
        draw.rectangle([10, 10, 112, 112], outline=0)
        draw.text((30, 50), "No Art", fill=0)
    
    # 2. Draw Text Details Underneath (starting at y=130)
    draw = ImageDraw.Draw(out_img)
    
    # Truncate strings to prevent overflow on 122px width (approx 15 chars max depending on font)
    display_title = (title[:15] + '..') if len(title) > 17 else title
    display_artist = (artist[:15] + '..') if len(artist) > 17 else artist
    
    draw.text((10, 130), display_title, fill=0)
    draw.text((10, 150), display_artist, fill=0)
    
    # Separator
    draw.line((10, 175, 112, 175), fill=0)
    
    # App indicator
    draw.text((10, 185), f"Via: {player}", fill=0)
    
    # Rotate the portrait image 90 degrees to fit the display_manager's landscape expectation
    final_img = out_img.rotate(90, expand=True)
    
    display_manager.draw_image(final_img)

def on_media_changed(track_info):
    """Callback from bluetooth monitor"""
    logger.info(f"Media changed: {track_info['title']} by {track_info['artist']}")
    try:
        draw_media_screen(track_info)
    except Exception as e:
        logger.error(f"Error drawing media screen: {e}")

def auto_refresh_loop():
    """Background thread to refresh the screen every 10 seconds."""
    while True:
        time.sleep(10)
        try:
            if display_enabled and bluetooth_monitor.current_track.get("status") == "Playing":
                draw_media_screen(bluetooth_monitor.current_track)
        except Exception as e:
            logger.error(f"Error in auto refresh loop: {e}")

def register(app):
    """Register API routes for this plugin."""
    app.include_router(router, prefix="/plugin/media", tags=["media-plugin"])
    bluetooth_monitor.register_callback(on_media_changed)
    
    t = threading.Thread(target=auto_refresh_loop, daemon=True)
    t.start()

def render(payload: dict):
    """Manual trigger to redraw current media."""
    draw_media_screen(bluetooth_monitor.current_track)

# --- NEW APIS FOR WEB DASHBOARD ---

@router.get("/state")
async def get_state():
    return JSONResponse({
        "track": bluetooth_monitor.current_track,
        "display_enabled": display_enabled
    })

@router.get("/art")
async def get_art():
    global _current_art_image
    if _current_art_image:
        buf = io.BytesIO()
        # save as jpeg
        _current_art_image.convert('RGB').save(buf, format='JPEG')
        buf.seek(0)
        return StreamingResponse(buf, media_type="image/jpeg")
    
    # return a 1x1 transparent png if no art
    empty = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x0bIDAT\x08\x99c\xf8\x0f\x04\x00\x09\xfb\x03\xfd\xe3U\xf2\x9c\x00\x00\x00\x00IEND\xaeB`\x82'
    return Response(content=empty, media_type="image/png")

@router.post("/action")
async def post_action(action: str = Form(...)):
    global display_enabled
    if action == "toggle_display":
        display_enabled = not display_enabled
        if display_enabled:
            draw_media_screen(bluetooth_monitor.current_track)
    else:
        # Pass Play, Pause, Next, Previous to DBus
        bluetooth_monitor.send_command(action)
    
    return RedirectResponse(url="/plugin/media/", status_code=303)

@router.get("/", response_class=HTMLResponse)
async def media_ui(request: Request):
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="/static/style.css">
        <title>Media Display Plugin</title>
        <style>
            .media-box {{
                background: rgba(0,0,0,0.2);
                padding: 1.5rem;
                border-radius: 12px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .track-title {{ font-size: 1.5rem; font-weight: bold; margin-top: 1rem; color: white; }}
            .track-artist {{ color: var(--text-muted); margin-bottom: 1.5rem; }}
            .album-art {{
                width: 200px;
                height: 200px;
                border-radius: 8px;
                object-fit: cover;
                background: #111;
                margin: 0 auto;
                box-shadow: 0 4px 15px rgba(0,0,0,0.5);
            }}
            .controls {{
                display: flex;
                justify-content: center;
                gap: 1.5rem;
                margin-bottom: 1.5rem;
            }}
            .controls form button {{
                background: rgba(255,255,255,0.1);
                border: 1px solid rgba(255,255,255,0.2);
                color: white;
                font-size: 1.5rem;
                border-radius: 50%;
                width: 60px;
                height: 60px;
                cursor: pointer;
                transition: all 0.2s;
                display: flex;
                align-items: center;
                justify-content: center;
            }}
            .controls form button:hover {{ background: rgba(255,255,255,0.2); transform: scale(1.05); }}
            .controls form button:active {{ transform: scale(0.95); }}
            
            .toggle-btn {{
                background: var(--glass-bg);
                border: 1px solid var(--glass-border);
                color: white;
                padding: 10px 20px;
                border-radius: 8px;
                cursor: pointer;
                transition: background 0.3s;
            }}
            .toggle-btn.off {{ background: #ef4444; border-color: #ef4444; }}
        </style>
    </head>
    <body class="dashboard-body" style="padding: 2rem;">
        <div class="glass-panel" style="padding: 2rem; max-width: 600px; margin: 0 auto;">
            <h2 style="text-align:center;">🎵 Media Remote</h2>
            
            <div class="media-box">
                <img id="albumArt" class="album-art" src="/plugin/media/art" alt="Album Art" onerror="this.src='data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs='">
                <div id="trackTitle" class="track-title">Loading...</div>
                <div id="trackArtist" class="track-artist">-</div>
                
                <div class="controls">
                    <form action="/plugin/media/action" method="POST" target="hiddenFrame">
                        <input type="hidden" name="action" value="Previous">
                        <button type="submit">⏮</button>
                    </form>
                    <form action="/plugin/media/action" method="POST" target="hiddenFrame">
                        <input type="hidden" name="action" id="playPauseAction" value="Play">
                        <button type="submit" id="playPauseBtn">⏯</button>
                    </form>
                    <form action="/plugin/media/action" method="POST" target="hiddenFrame">
                        <input type="hidden" name="action" value="Next">
                        <button type="submit">⏭</button>
                    </form>
                </div>
                
                <form action="/plugin/media/action" method="POST" target="hiddenFrame" style="margin-top: 1rem;">
                    <input type="hidden" name="action" value="toggle_display">
                    <button type="submit" id="toggleBtn" class="toggle-btn">Screen Sync: ON</button>
                </form>
            </div>
            
            <div style="text-align: center;">
                <a href="/dashboard" style="color: var(--text-muted);">Back to Dashboard</a>
            </div>
            
            <!-- Hidden iframe to prevent page reload on button clicks -->
            <iframe name="hiddenFrame" style="display:none;"></iframe>
        </div>

        <script>
            let currentStatus = "";
            let currentSongKey = "";
            
            async function updateState() {{
                try {{
                    const res = await fetch('/plugin/media/state');
                    const data = await res.json();
                    
                    const track = data.track;
                    
                    // Update Art if song changed
                    const newSongKey = track.title + "-" + track.artist;
                    if (newSongKey !== currentSongKey) {{
                        currentSongKey = newSongKey;
                        document.getElementById('albumArt').src = "/plugin/media/art?ts=" + new Date().getTime();
                    }}
                    
                    document.getElementById('trackTitle').innerText = track.title || "Unknown Title";
                    document.getElementById('trackArtist').innerText = track.artist || "Unknown Artist";
                    
                    // Update Toggle Button
                    const toggleBtn = document.getElementById('toggleBtn');
                    if (data.display_enabled) {{
                        toggleBtn.innerText = "Screen Sync: ON (Click to Disable)";
                        toggleBtn.className = "toggle-btn";
                    }} else {{
                        toggleBtn.innerText = "Screen Sync: OFF (Click to Enable)";
                        toggleBtn.className = "toggle-btn off";
                    }}
                    
                }} catch (e) {{
                    console.error("Failed to fetch state", e);
                }}
            }}
            
            // Poll every 5 seconds
            setInterval(updateState, 5000);
            updateState();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)
