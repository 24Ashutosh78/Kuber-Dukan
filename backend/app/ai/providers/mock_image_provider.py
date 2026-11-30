import io
import math
import random
from typing import Any, Dict
from PIL import Image, ImageDraw, ImageFilter
from .base_image_provider import BaseImageProvider

class MockImageProvider(BaseImageProvider):
    """
    Offline zero-cost image provider using Python Pillow procedural generation.
    Renders high-quality festival backgrounds with ambient warm lighting,
    golden bokeh, festive color gradients, and motif accents without external GPUs.
    """

    def __init__(self, model_name: str = "mock-flux-schnell", **kwargs):
        super().__init__(model_name, **kwargs)

    async def generate_background(
        self,
        prompt: str,
        festival: str = "Diwali",
        style: str = "Premium festive",
        width: int = 1080,
        height: int = 1080,
        **kwargs
    ) -> bytes:
        img = Image.new("RGBA", (width, height), (0, 0, 0, 255))
        draw = ImageDraw.Draw(img)

        # 1. Palette Selection by Festival and Style
        fest_lower = festival.lower()
        if "holi" in fest_lower:
            c_top = (75, 15, 110)      # Rich Purple
            c_bot = (220, 50, 95)      # Vibrant Gulal Pink
            accent = (255, 200, 50)    # Sunny Yellow
        elif "christmas" in fest_lower:
            c_top = (10, 45, 25)       # Pine Green
            c_bot = (130, 20, 30)      # Crimson Red
            accent = (255, 215, 100)   # Star Gold
        elif "eid" in fest_lower:
            c_top = (10, 35, 45)       # Midnight Emerald
            c_bot = (20, 80, 70)       # Royal Green
            accent = (245, 215, 110)   # Crescent Gold
        elif "minimal" in style.lower():
            c_top = (25, 35, 40)       # Slate Charcoal
            c_bot = (45, 60, 65)       # Soft Graphite
            accent = (215, 243, 107)   # Lime Gold
        elif "traditional" in style.lower():
            c_top = (110, 20, 20)      # Vermillion Maroon
            c_bot = (180, 85, 20)      # Marigold Saffron
            accent = (255, 220, 100)   # Gold
        else: # Premium festive (Diwali default)
            c_top = (18, 12, 38)       # Deep Royal Indigo
            c_bot = (95, 32, 22)       # Warm Festive Amber
            accent = (255, 205, 80)    # Diya Gold

        # 2. Render Vertical Color Gradient
        for y in range(height):
            ratio = y / max(1, height - 1)
            r = int(c_top[0] * (1 - ratio) + c_bot[0] * ratio)
            g = int(c_top[1] * (1 - ratio) + c_bot[1] * ratio)
            b = int(c_top[2] * (1 - ratio) + c_bot[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

        # 3. Add Ambient Golden Bokeh Orbs
        bokeh_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        b_draw = ImageDraw.Draw(bokeh_layer)

        rng = random.Random(42)  # Deterministic seed for aesthetic balance
        for _ in range(40):
            bx = rng.randint(0, width)
            by = rng.randint(0, height)
            radius = rng.randint(25, 120)
            alpha = rng.randint(15, 55)
            glow_col = (accent[0], accent[1], accent[2], alpha)
            b_draw.ellipse(
                [(bx - radius, by - radius), (bx + radius, by + radius)],
                fill=glow_col
            )

        # 4. Add Radial Diya / Bottom Festive Glow
        center_x = width // 2
        glow_y = int(height * 0.82)
        for rad in range(350, 50, -25):
            alpha = int(45 * (1 - rad / 350))
            b_draw.ellipse(
                [(center_x - rad, glow_y - int(rad * 0.6)), (center_x + rad, glow_y + int(rad * 0.6))],
                fill=(accent[0], accent[1], accent[2], alpha)
            )

        # Soften lighting
        bokeh_layer = bokeh_layer.filter(ImageFilter.GaussianBlur(12))
        img = Image.alpha_composite(img, bokeh_layer)

        # 5. Add Subtle Star Sparkles
        sparkle_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        s_draw = ImageDraw.Draw(sparkle_layer)
        for _ in range(60):
            sx = rng.randint(20, width - 20)
            sy = rng.randint(20, height - 20)
            s_len = rng.randint(3, 8)
            s_alpha = rng.randint(80, 200)
            s_col = (255, 255, 240, s_alpha)
            s_draw.line([(sx - s_len, sy), (sx + s_len, sy)], fill=s_col, width=1)
            s_draw.line([(sx, sy - s_len), (sx, sy + s_len)], fill=s_col, width=1)

        img = Image.alpha_composite(img, sparkle_layer)

        # Output PNG buffer
        buffer = io.BytesIO()
        img.convert("RGB").save(buffer, format="PNG", quality=95)
        return buffer.getvalue()

    async def check_health(self) -> Dict[str, Any]:
        return {
            "status": "online",
            "provider": "mock",
            "model": self.model_name,
            "requires_gpu": False,
            "note": "Pillow procedural festive background generation active."
        }
