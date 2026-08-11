import io
from fastapi import APIRouter, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from core.display.manager import display_manager
from PIL import Image, ImageOps, ImageSequence

router = APIRouter()

def register(app):
    """Register API routes for this plugin."""
    app.include_router(router, prefix="/plugin/images", tags=["image-plugin"])

def render(payload: dict):
    """Render the image to the e-paper display."""
    image_bytes = payload.get("image_bytes")
    rotate_angle = payload.get("rotate", 0)
    
    if not image_bytes:
        return
        
    try:
        # Load image with PIL
        image = Image.open(io.BytesIO(image_bytes))
        
        # Ensure we are on the first frame if it's a GIF/animated image
        if hasattr(image, 'is_animated') and image.is_animated:
            image.seek(0)
            
        # Convert to RGB to flatten any transparency/palettes before processing
        image = image.convert("RGB")
        
        # Rotate if requested
        if rotate_angle != 0:
            # expand=True ensures the image canvas is expanded to hold the rotated image
            image = image.rotate(-rotate_angle, expand=True, resample=Image.BICUBIC)
            
        # Get target dimensions from display manager
        target_size = (display_manager.width, display_manager.height)
        
        # Properly size and compress to show on the ratio of the screen
        # ImageOps.pad resizes and pads the image to fit the target size perfectly without stretching
        # using a white background for padding.
        image = ImageOps.pad(image, target_size, color=(255, 255, 255))
        
        display_manager.init_display()
        display_manager.draw_image(image)
    except Exception as e:
        print(f"Error rendering image: {e}")

@router.get("/", response_class=HTMLResponse)
async def image_ui(request: Request):
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="/static/style.css">
        <title>Image Plugin</title>
        <style>
            .file-upload-wrapper {
                position: relative;
                width: 100%;
                height: 150px;
                border: 2px dashed var(--glass-border);
                border-radius: 8px;
                display: flex;
                align-items: center;
                justify-content: center;
                margin-bottom: 1rem;
                cursor: pointer;
            }
            .file-upload-wrapper input[type="file"] {
                position: absolute;
                width: 100%;
                height: 100%;
                opacity: 0;
                cursor: pointer;
            }
        </style>
    </head>
    <body class="dashboard-body" style="padding: 2rem;">
        <div class="glass-panel" style="padding: 2rem; max-width: 600px; margin: 0 auto;">
            <h2>🖼️ Image Display</h2>
            
            <form action="/plugin/images/render" method="POST" enctype="multipart/form-data" style="margin-top: 1rem;">
                <div class="file-upload-wrapper">
                    <span style="color: var(--text-muted)">Tap to select an image (JPG, PNG, GIF)</span>
                    <input type="file" name="file" id="fileInput" accept="image/*" required>
                </div>
                
                <div class="input-group" style="margin-bottom: 1.5rem;">
                    <select name="rotate" id="rotateInput" style="width: 100%; padding: 1rem; background: rgba(15, 23, 42, 0.5); border: 1px solid var(--glass-border); border-radius: 8px; color: var(--text-main); font-size: 1rem; outline: none;">
                        <option value="0">No Rotation</option>
                        <option value="90">Rotate 90° Clockwise</option>
                        <option value="180">Rotate 180°</option>
                        <option value="270">Rotate 270° Clockwise</option>
                    </select>
                </div>
                
                <!-- Live Preview Section -->
                <div style="margin-bottom: 1.5rem; text-align: center;">
                    <p style="color: var(--text-muted); margin-bottom: 0.5rem;">E-Paper Preview</p>
                    <canvas id="previewCanvas" width="250" height="122" style="background: white; border: 1px solid #333; border-radius: 4px; box-shadow: 0 4px 6px rgba(0,0,0,0.3); display: none; margin: 0 auto;"></canvas>
                </div>
                
                <button type="submit" class="btn-primary">Send to Display</button>
            </form>
            <br>
            <div style="text-align: center;">
                <a href="/dashboard" style="color: var(--text-muted);">Back to Dashboard</a>
            </div>
        </div>
        
        <script>
            const fileInput = document.getElementById('fileInput');
            const rotateInput = document.getElementById('rotateInput');
            const canvas = document.getElementById('previewCanvas');
            const ctx = canvas.getContext('2d', { willReadFrequently: true });
            let currentImage = null;

            function drawPreview() {
                if (!currentImage) return;
                
                canvas.style.display = "block";
                const angle = parseInt(rotateInput.value);
                
                // Clear canvas
                ctx.fillStyle = "white";
                ctx.fillRect(0, 0, canvas.width, canvas.height);
                
                ctx.save();
                
                // Handle rotation around center
                ctx.translate(canvas.width / 2, canvas.height / 2);
                ctx.rotate(-angle * Math.PI / 180); // python PIL rotate is counter-clockwise by default
                
                // Calculate scale to fit (like ImageOps.pad)
                let sw = canvas.width;
                let sh = canvas.height;
                if (angle === 90 || angle === 270) {
                    sw = canvas.height;
                    sh = canvas.width;
                }
                
                const scale = Math.min(sw / currentImage.width, sh / currentImage.height);
                const w = currentImage.width * scale;
                const h = currentImage.height * scale;
                
                ctx.drawImage(currentImage, -w / 2, -h / 2, w, h);
                ctx.restore();
                
                // Apply black & white threshold to simulate E-Paper
                const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                const data = imgData.data;
                for (let i = 0; i < data.length; i += 4) {
                    const avg = (data[i] + data[i+1] + data[i+2]) / 3;
                    const val = avg < 128 ? 0 : 255;
                    data[i] = data[i+1] = data[i+2] = val;
                }
                ctx.putImageData(imgData, 0, 0);
            }

            fileInput.addEventListener('change', (e) => {
                const file = e.target.files[0];
                if (!file) return;
                
                const reader = new FileReader();
                reader.onload = (event) => {
                    const img = new Image();
                    img.onload = () => {
                        currentImage = img;
                        drawPreview();
                    };
                    img.src = event.target.result;
                };
                reader.readAsDataURL(file);
            });
            
            rotateInput.addEventListener('change', drawPreview);
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@router.post("/render")
async def handle_render(file: UploadFile = File(...), rotate: int = Form(0)):
    contents = await file.read()
    render({"image_bytes": contents, "rotate": rotate})
    return RedirectResponse(url="/plugin/images/", status_code=303)
