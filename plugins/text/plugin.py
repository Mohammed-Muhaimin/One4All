import os
import urllib.request
from pathlib import Path
from fastapi import APIRouter, Form, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from core.display.manager import display_manager
from PIL import ImageDraw, ImageFont

router = APIRouter()
logger = __import__("logging").getLogger(__name__)

FONTS_DIR = Path(__file__).parent / "fonts"
FONTS = {
    "Roboto": "https://github.com/google/fonts/raw/main/apache/roboto/Roboto-Regular.ttf",
    "Courier Prime": "https://github.com/google/fonts/raw/main/ofl/courierprime/CourierPrime-Regular.ttf",
    "Lora": "https://github.com/google/fonts/raw/main/ofl/lora/Lora-Regular.ttf"
}

def ensure_fonts():
    """Downloads some free Google fonts if they don't exist."""
    if not FONTS_DIR.exists():
        FONTS_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in FONTS.items():
        font_path = FONTS_DIR / f"{name.replace(' ', '')}.ttf"
        if not font_path.exists():
            try:
                logger.info(f"Downloading font {name}...")
                urllib.request.urlretrieve(url, str(font_path))
            except Exception as e:
                logger.error(f"Failed to download font {name}: {e}")

def wrap_text(text, font, max_width):
    """Wraps text precisely using the actual pixel width of the font."""
    lines = []
    # Handle explicit newlines
    for paragraph in text.split('\n'):
        words = paragraph.split(' ')
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            # getlength gives pixel width of the string
            length = font.getlength(test_line)
            if length <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    # Single word is wider than max_width
                    lines.append(word)
                    current_line = []
        if current_line:
            lines.append(' '.join(current_line))
    return lines

def register(app):
    """Register API routes for this plugin."""
    # Download fonts in the background/on startup
    import threading
    threading.Thread(target=ensure_fonts, daemon=True).start()
    
    app.include_router(router, prefix="/plugin/text", tags=["text-plugin"])

def render(payload: dict):
    """Render the text to the e-paper display."""
    text = payload.get("text", "")
    font_name = payload.get("font", "Roboto")
    size = payload.get("size", 20)
    
    display_manager.init_display()
    image = display_manager.get_blank_image()
    draw = ImageDraw.Draw(image)
    
    # Try to load the requested font
    font_path = FONTS_DIR / f"{font_name.replace(' ', '')}.ttf"
    try:
        font = ImageFont.truetype(str(font_path), size)
    except Exception:
        # Fallback to default PIL font if not found/downloaded yet
        font = ImageFont.load_default()
    
    # 10px padding on left and right
    max_width = display_manager.width - 20 
    
    # Wrap the text
    lines = wrap_text(text, font, max_width)
    
    # Draw it
    y_offset = 10
    # get font height approximation
    try:
        bbox = font.getbbox("A")
        line_height = bbox[3] - bbox[1] + 4 # add 4px spacing
    except AttributeError:
        # For default font
        line_height = 14
        
    for line in lines:
        if y_offset > display_manager.height:
            break # Cut off if it goes past the bottom
        draw.text((10, y_offset), line, font=font, fill=0)
        y_offset += line_height
    
    display_manager.draw_image(image)

@router.get("/", response_class=HTMLResponse)
async def text_ui(request: Request):
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="/static/style.css">
        <link href="https://fonts.googleapis.com/css2?family=Courier+Prime&family=Lora&family=Roboto&display=swap" rel="stylesheet">
        <title>Text Plugin</title>
        <style>
            textarea {
                width: 100%;
                min-height: 120px;
                background: rgba(15, 23, 42, 0.5);
                border: 1px solid var(--glass-border);
                border-radius: 8px;
                color: var(--text-main);
                padding: 1rem;
                font-size: 1rem;
                margin-bottom: 1rem;
                resize: vertical;
            }
            select {
                width: 100%;
                padding: 1rem;
                background: rgba(15, 23, 42, 0.5);
                border: 1px solid var(--glass-border);
                border-radius: 8px;
                color: var(--text-main);
                font-size: 1rem;
                margin-bottom: 1rem;
            }
        </style>
    </head>
    <body class="dashboard-body" style="padding: 2rem;">
        <div class="glass-panel" style="padding: 2rem; max-width: 600px; margin: 0 auto;">
            <h2>📝 Text Display</h2>
            <form action="/plugin/text/render" method="POST" style="margin-top: 1rem;">
                
                <textarea name="text" id="textInput" required placeholder="Type your message here..."></textarea>
                
                <div style="display: flex; gap: 1rem;">
                    <div style="flex: 1;">
                        <label style="display: block; margin-bottom: 0.5rem; color: var(--text-muted);">Font</label>
                        <select name="font" id="fontInput">
                            <option value="Roboto">Roboto (Clean)</option>
                            <option value="Courier Prime">Courier (Typewriter)</option>
                            <option value="Lora">Lora (Elegant)</option>
                        </select>
                    </div>
                    <div style="flex: 1;">
                        <label style="display: block; margin-bottom: 0.5rem; color: var(--text-muted);">Size</label>
                        <select name="size" id="sizeInput">
                            <option value="16">Small</option>
                            <option value="22" selected>Medium</option>
                            <option value="32">Large</option>
                            <option value="48">Huge</option>
                        </select>
                    </div>
                </div>
                
                <!-- Live Preview Section -->
                <div style="margin-top: 1.5rem; text-align: center;">
                    <p style="color: var(--text-muted); margin-bottom: 0.5rem;">E-Paper Preview</p>
                    <div id="previewBox" style="
                        width: 250px; 
                        height: 122px; 
                        background: white; 
                        color: black; 
                        margin: 0 auto;
                        border: 1px solid #333; 
                        border-radius: 4px; 
                        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
                        overflow: hidden;
                        text-align: left;
                        padding: 10px;
                        box-sizing: border-box;
                        font-family: 'Roboto', sans-serif;
                        font-size: 22px;
                        line-height: 1.2;
                        word-wrap: break-word;
                        white-space: pre-wrap;
                    "></div>
                </div>
                
                <button type="submit" class="btn-primary" style="margin-top: 1.5rem;">Send to Display</button>
            </form>
            <br>
            <div style="text-align: center;">
                <a href="/dashboard" style="color: var(--text-muted);">Back to Dashboard</a>
            </div>
        </div>
        
        <script>
            const textInput = document.getElementById('textInput');
            const fontInput = document.getElementById('fontInput');
            const sizeInput = document.getElementById('sizeInput');
            const previewBox = document.getElementById('previewBox');
            
            function updatePreview() {
                previewBox.innerText = textInput.value;
                
                const fontMap = {
                    "Roboto": "'Roboto', sans-serif",
                    "Courier Prime": "'Courier Prime', monospace",
                    "Lora": "'Lora', serif"
                };
                
                previewBox.style.fontFamily = fontMap[fontInput.value] || "'Roboto', sans-serif";
                previewBox.style.fontSize = sizeInput.value + "px";
            }
            
            textInput.addEventListener('input', updatePreview);
            fontInput.addEventListener('change', updatePreview);
            sizeInput.addEventListener('change', updatePreview);
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@router.post("/render")
async def handle_render(text: str = Form(...), font: str = Form("Roboto"), size: int = Form(22)):
    render({"text": text, "font": font, "size": size})
    return RedirectResponse(url="/plugin/text/", status_code=303)
