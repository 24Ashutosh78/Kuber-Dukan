import io
import os
import logging
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from ..ai.factory import get_image_provider

logger = logging.getLogger(__name__)

# Base output directory for posters
STATIC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "static", "posters"))
os.makedirs(STATIC_DIR, exist_ok=True)

def _get_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    """Safely resolve high-quality TTF fonts with universal fallback."""
    candidate_paths = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/SFNSText.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidate_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()

def _draw_rounded_rect(draw: ImageDraw.ImageDraw, coords: Tuple[int, int, int, int], radius: int, fill: Any, outline: Any = None, width: int = 1):
    """Draw a smooth rounded rectangle."""
    draw.rounded_rectangle(coords, radius=radius, fill=fill, outline=outline, width=width)

def _draw_text_centered(draw: ImageDraw.ImageDraw, text: str, y: int, width: int, font: ImageFont.ImageFont, fill: Tuple[int, int, int, int], shadow: bool = False):
    """Draw horizontally centered text with optional drop shadow."""
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
    except Exception:
        text_w = len(text) * (font.size if hasattr(font, 'size') else 12) * 0.55
    x = (width - text_w) // 2

    if shadow:
        draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, 140))
    draw.text((x, y), text, font=font, fill=fill)

async def compose_festival_poster(
    business_data: Dict[str, Any],
    campaign_data: Dict[str, Any],
    campaign_id: int | str
) -> Dict[str, str]:
    """
    Step 1: Generate AI visual background.
    Step 2: Compose professional promotional typography & branding via Pillow.
    Step 3: Export 4 production sizes (Story 1080x1920, Feed 1080x1350, Google 1200x900, High-Res).
    Step 4: Save and return asset URLs.
    """
    image_provider = get_image_provider()

    business_name = business_data.get("name", "Local Business").upper()
    category = business_data.get("category", "")
    locality = business_data.get("locality", "Local Area")
    city = business_data.get("city", "")
    contact = business_data.get("contact_number", "")
    logo_path = business_data.get("logo_url")

    festival = campaign_data.get("festival", "Diwali")
    discount = campaign_data.get("discount_value", "20% OFF")
    offer_desc = campaign_data.get("offer_description", "Special Festive Discount")
    products = campaign_data.get("applicable_products", "All Festive Items")
    terms = campaign_data.get("terms_and_conditions", "T&C Apply · Valid for a limited period")
    template_name = campaign_data.get("poster_style", "Premium festive")

    # Step 1: Generate base festival background at master canvas size (1080 x 1350)
    master_w, master_h = 1080, 1350
    bg_bytes = await image_provider.generate_background(
        prompt=f"{festival} festival commercial background for {business_name} {category}",
        festival=festival,
        style=template_name,
        width=master_w,
        height=master_h
    )

    base_bg = Image.open(io.BytesIO(bg_bytes)).convert("RGBA")
    if base_bg.size != (master_w, master_h):
        base_bg = base_bg.resize((master_w, master_h), Image.Resampling.LANCZOS)

    # Step 2: Overlay Typography & Festive Badges based on Template
    canvas = base_bg.copy()
    overlay = Image.new("RGBA", (master_w, master_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Template Design Variation
    if "minimal" in template_name.lower():
        # Modern Minimal Template: Sleek white/graphite card with crisp contrast
        _draw_rounded_rect(draw, (60, 60, master_w - 60, master_h - 60), radius=24, fill=(16, 28, 32, 210), outline=(215, 243, 107, 230), width=2)
        # Header Business Pill
        _draw_rounded_rect(draw, (master_w // 2 - 250, 95, master_w // 2 + 250, 160), radius=16, fill=(215, 243, 107, 255))
        f_brand = _get_font(28, bold=True)
        _draw_text_centered(draw, business_name, 112, master_w, f_brand, (16, 36, 40, 255))

        f_fest = _get_font(52, bold=True)
        _draw_text_centered(draw, f"✨ {festival.upper()} OFFERS ✨", 220, master_w, f_fest, (255, 255, 255, 255), shadow=True)

        # Big Discount Card
        _draw_rounded_rect(draw, (master_w // 2 - 320, 340, master_w // 2 + 320, 560), radius=28, fill=(215, 243, 107, 30), outline=(215, 243, 107, 220), width=3)
        f_disc = _get_font(105, bold=True)
        _draw_text_centered(draw, discount, 365, master_w, f_disc, (215, 243, 107, 255), shadow=True)
        f_sub = _get_font(30, bold=False)
        _draw_text_centered(draw, "ON SELECTED ITEMS", 495, master_w, f_sub, (255, 255, 255, 230))

        # Products & Offer
        f_prod = _get_font(36, bold=True)
        _draw_text_centered(draw, products[:45], 640, master_w, f_prod, (255, 255, 255, 255))
        f_desc = _get_font(26, bold=False)
        _draw_text_centered(draw, offer_desc[:65], 700, master_w, f_desc, (200, 220, 215, 240))

        # Footer CTA
        _draw_rounded_rect(draw, (120, master_h - 220, master_w - 120, master_h - 110), radius=18, fill=(215, 243, 107, 255))
        f_cta = _get_font(32, bold=True)
        _draw_text_centered(draw, f"📞 Call / WhatsApp: {contact}", master_h - 195, master_w, f_cta, (16, 36, 40, 255))
        f_loc = _get_font(22, bold=False)
        _draw_text_centered(draw, f"📍 {locality}, {city} · {terms}", master_h - 90, master_w, f_loc, (170, 195, 190, 220))

    elif "traditional" in template_name.lower():
        # Traditional Indian Festive: Rich gold borders, festive saffron accents
        _draw_rounded_rect(draw, (40, 40, master_w - 40, master_h - 40), radius=16, fill=(40, 10, 10, 180), outline=(255, 215, 80, 240), width=4)
        _draw_rounded_rect(draw, (56, 56, master_w - 56, master_h - 56), radius=12, fill=None, outline=(255, 215, 80, 150), width=1)

        f_brand = _get_font(42, bold=True)
        _draw_text_centered(draw, f"★ {business_name} ★", 95, master_w, f_brand, (255, 220, 100, 255), shadow=True)

        f_fest = _get_font(60, bold=True)
        _draw_text_centered(draw, f"शुभ {festival.upper()} ऑफर", 180, master_w, f_fest, (255, 245, 220, 255), shadow=True)

        # Traditional Ornate Oval Badge
        badge_y = 330
        _draw_rounded_rect(draw, (master_w // 2 - 340, badge_y, master_w // 2 + 340, badge_y + 240), radius=35, fill=(140, 25, 20, 230), outline=(255, 215, 80, 255), width=3)
        f_disc = _get_font(110, bold=True)
        _draw_text_centered(draw, discount, badge_y + 25, master_w, f_disc, (255, 225, 90, 255), shadow=True)
        f_sub = _get_font(28, bold=True)
        _draw_text_centered(draw, "FESTIVE MEGA DISCOUNT", badge_y + 175, master_w, f_sub, (255, 255, 255, 240))

        f_prod = _get_font(36, bold=True)
        _draw_text_centered(draw, products[:45], 650, master_w, f_prod, (255, 235, 180, 255))
        f_desc = _get_font(26, bold=False)
        _draw_text_centered(draw, offer_desc[:65], 710, master_w, f_desc, (255, 255, 255, 220))

        # Bottom Bar
        _draw_rounded_rect(draw, (100, master_h - 220, master_w - 100, master_h - 110), radius=20, fill=(255, 215, 80, 255))
        f_cta = _get_font(32, bold=True)
        _draw_text_centered(draw, f"📞 ऑर्डर करें / WhatsApp: {contact}", master_h - 195, master_w, f_cta, (90, 15, 15, 255))
        f_loc = _get_font(22, bold=False)
        _draw_text_centered(draw, f"📍 {locality}, {city} · {terms}", master_h - 90, master_w, f_loc, (240, 215, 170, 220))

    else:
        # Premium Festive (Default Agency Style): Deep royal background with golden accents
        _draw_rounded_rect(draw, (45, 45, master_w - 45, master_h - 45), radius=20, fill=(12, 10, 25, 170), outline=(255, 205, 75, 210), width=3)

        f_brand = _get_font(40, bold=True)
        _draw_text_centered(draw, f"✨ {business_name} ✨", 95, master_w, f_brand, (255, 255, 255, 255), shadow=True)

        f_fest = _get_font(56, bold=True)
        _draw_text_centered(draw, f"GRAND {festival.upper()} CELEBRATION", 175, master_w, f_fest, (255, 215, 95, 255), shadow=True)

        # Center Royal Diya Badge
        badge_top = 310
        _draw_rounded_rect(draw, (master_w // 2 - 340, badge_top, master_w // 2 + 340, badge_top + 240), radius=30, fill=(28, 14, 42, 220), outline=(255, 210, 80, 255), width=3)
        f_disc = _get_font(115, bold=True)
        _draw_text_centered(draw, discount, badge_top + 20, master_w, f_disc, (255, 215, 80, 255), shadow=True)
        f_sub = _get_font(30, bold=True)
        _draw_text_centered(draw, "FESTIVE SPECIAL DISCOUNT", badge_top + 175, master_w, f_sub, (255, 255, 255, 240))

        f_prod = _get_font(38, bold=True)
        _draw_text_centered(draw, products[:45], 635, master_w, f_prod, (255, 255, 255, 255))
        f_desc = _get_font(26, bold=False)
        _draw_text_centered(draw, offer_desc[:65], 700, master_w, f_desc, (230, 225, 240, 220))

        # Bottom CTA Banner
        _draw_rounded_rect(draw, (90, master_h - 220, master_w - 90, master_h - 110), radius=18, fill=(255, 205, 75, 255))
        f_cta = _get_font(33, bold=True)
        _draw_text_centered(draw, f"📞 WhatsApp / Call: {contact}", master_h - 195, master_w, f_cta, (20, 10, 30, 255))
        f_loc = _get_font(22, bold=False)
        _draw_text_centered(draw, f"📍 {locality}, {city} · {terms}", master_h - 90, master_w, f_loc, (220, 210, 235, 220))

    # Composite typography onto background
    composed_master = Image.alpha_composite(canvas, overlay)

    # Step 3: Export 4 Required Production Sizes
    # 1. Instagram Feed: 1080 x 1350 (4:5)
    feed_img = composed_master.copy()

    # 2. Instagram Story / WhatsApp Status: 1080 x 1920 (9:16)
    story_img = Image.new("RGBA", (1080, 1920), (12, 10, 25, 255))
    # Fill background and center content
    story_bg = composed_master.resize((1080, 1350), Image.Resampling.LANCZOS)
    story_img.paste(story_bg, (0, (1920 - 1350) // 2))
    s_draw = ImageDraw.Draw(story_img)
    _draw_text_centered(s_draw, f"✨ {business_name} ✨", 140, 1080, _get_font(42, bold=True), (255, 215, 80, 255), shadow=True)
    _draw_text_centered(s_draw, f"SWIPE UP / CALL: {contact}", 1760, 1080, _get_font(34, bold=True), (255, 215, 80, 255), shadow=True)

    # 3. Google Business Profile Creative: 1200 x 900 (4:3)
    google_img = composed_master.resize((1200, 900), Image.Resampling.LANCZOS)

    # 4. High-Res Downloadable: 1080 x 1350
    high_res_img = composed_master.copy()

    # Step 4: Save all formats to disk
    campaign_dir = os.path.join(STATIC_DIR, str(campaign_id))
    os.makedirs(campaign_dir, exist_ok=True)

    feed_path = os.path.join(campaign_dir, "feed_1080x1350.png")
    story_path = os.path.join(campaign_dir, "story_1080x1920.png")
    google_path = os.path.join(campaign_dir, "google_1200x900.png")
    high_res_path = os.path.join(campaign_dir, "high_res.png")
    bg_path = os.path.join(campaign_dir, "background_raw.png")

    feed_img.convert("RGB").save(feed_path, format="PNG", quality=95)
    story_img.convert("RGB").save(story_path, format="PNG", quality=95)
    google_img.convert("RGB").save(google_path, format="PNG", quality=95)
    high_res_img.convert("RGB").save(high_res_path, format="PNG", quality=95)
    base_bg.convert("RGB").save(bg_path, format="PNG", quality=90)

    # Return public URLs
    base_url = "/static/posters"
    return {
        "feed_url": f"{base_url}/{campaign_id}/feed_1080x1350.png",
        "story_url": f"{base_url}/{campaign_id}/story_1080x1920.png",
        "google_url": f"{base_url}/{campaign_id}/google_1200x900.png",
        "high_res_url": f"{base_url}/{campaign_id}/high_res.png",
        "background_url": f"{base_url}/{campaign_id}/background_raw.png",
        "template_name": template_name
    }
