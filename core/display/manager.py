import logging
from PIL import Image, ImageDraw, ImageFont
import time
import socket
import qrcode

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import the Waveshare library. 
# If it fails (e.g. running on a PC for development), use a mock.
try:
    from waveshare_epd import epd2in13_V4
    HAS_EPD = True
except ImportError:
    logger.warning("waveshare_epd not found. Using Mock Display Manager.")
    HAS_EPD = False

class DisplayManager:
    def __init__(self):
        self.width = 250
        self.height = 122
        self.epd = None
        self.font = None
        self.has_epd = HAS_EPD
        
        if self.has_epd:
            try:
                self.epd = epd2in13_V4.EPD()
                self.width = self.epd.height # Note: Waveshare usually defines width=122, height=250 in portrait, we want landscape.
                self.height = self.epd.width
            except Exception as e:
                logger.error(f"Error initializing EPD: {e}")
                self.has_epd = False

    def init_display(self):
        """Initializes the display hardware."""
        if self.epd:
            logger.info("Initializing EPD hardware...")
            self.epd.init()
            self.epd.Clear(0xFF)
        else:
            logger.info("Mock Display: init_display() called.")

    def get_blank_image(self):
        """Returns a blank white Pillow Image of the correct dimensions."""
        return Image.new('1', (self.width, self.height), 255) # 255: white

    def draw_image(self, image):
        """Draws a Pillow Image to the display."""
        if image.size != (self.width, self.height):
            image = image.resize((self.width, self.height))
        
        # Convert to 1-bit color
        image = image.convert('1')

        if self.epd:
            logger.info("Updating EPD display...")
            # Note: For landscape, we might need to rotate based on how Waveshare handles it.
            # Usually epd.getbuffer expects portrait for 2.13, so we may need to rotate the image.
            # Let's rotate 90 degrees if width > height
            # But wait, Waveshare getbuffer usually handles the raw matrix.
            # For 2.13 v4, typical landscape rendering requires generating the image in landscape,
            # and passing it to getbuffer. We might need to tweak rotation during testing.
            self.epd.display(self.epd.getbuffer(image))
        else:
            logger.info("Mock Display: draw_image() called. Saving mock_display.png.")
            image.save("mock_display.png")

    def sleep(self):
        """Puts the display to sleep."""
        if self.epd:
            logger.info("Putting EPD to sleep...")
            self.epd.sleep()
        else:
            logger.info("Mock Display: sleep() called.")

    def draw_boot_screen(self):
        """Draws the initial boot screen with IP address."""
        self.init_display()
        image = self.get_blank_image()
        draw = ImageDraw.Draw(image)
        
        # Try to get the local IP address
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # doesn't even have to be reachable
            s.connect(('10.255.255.255', 1))
            IP = s.getsockname()[0]
        except Exception:
            IP = '127.0.0.1'
        finally:
            s.close()

        # Draw text
        draw.text((10, 10), "One 4 All OS", fill=0)
        draw.text((10, 30), f"IP: {IP}", fill=0)
        draw.text((10, 50), "1. Connect to WiFi", fill=0)
        draw.text((10, 70), "2. Scan QR or visit IP", fill=0)
        draw.text((10, 90), "Password: 1125", fill=0)
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=3,
            border=1,
        )
        qr.add_data(f"http://{IP}")
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        # Paste QR code on the right side
        # extract the underlying PIL Image to avoid ValueError on some Pillow versions
        qr_img_pil = qr_img.get_image()
        image.paste(qr_img_pil, (150, 15))
        
        self.draw_image(image)

# Singleton instance
display_manager = DisplayManager()
