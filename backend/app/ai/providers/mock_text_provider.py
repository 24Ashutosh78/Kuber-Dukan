import json
import logging
from typing import Any, Dict, Optional
from .base_text_provider import BaseTextProvider

logger = logging.getLogger(__name__)

class MockTextProvider(BaseTextProvider):
    """
    Offline zero-cost text provider.
    Returns realistic, structured festival marketing campaign content
    dynamically adapted to the business and festival in the prompt.
    """

    def __init__(self, model_name: str = "mock-qwen-2.5-7b", **kwargs):
        super().__init__(model_name, **kwargs)

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1500,
        **kwargs
    ) -> str:
        logger.info(f"[MockTextProvider] Generating content with model={self.model_name}")

        # Extract basic keywords from prompt if present
        business_name = "Sharma Sweets"
        festival = "Diwali"
        discount = "20% OFF"
        locality = "Dhanbad, Jharkhand"
        contact = "+91 98765 43210"

        for line in prompt.splitlines():
            lowered = line.lower()
            if "business name:" in lowered:
                business_name = line.split(":", 1)[1].strip()
            elif "festival:" in lowered:
                festival = line.split(":", 1)[1].strip()
            elif "discount:" in lowered or "offer:" in lowered:
                discount = line.split(":", 1)[1].strip()
            elif "locality:" in lowered or "location:" in lowered:
                locality = line.split(":", 1)[1].strip()
            elif "contact:" in lowered:
                contact = line.split(":", 1)[1].strip()

        mock_response = {
            "whatsapp": {
                "short_message": f"✨ *{festival.upper()} SPECIAL at {business_name}!* Enjoy {discount} on festive favorites! Order now: {contact} 🪔",
                "detailed_message": (
                    f"🎉 *Celebrate this {festival} with {business_name}!* 🪔✨\n\n"
                    f"Treat your loved ones with the finest festive delights in {locality}!\n\n"
                    f"🎁 *Festive Dhamaka Offer:* Enjoy up to *{discount}* on premium gift boxes & festive favorites.\n\n"
                    f"✅ 100% Pure, Fresh & Hygienic Quality\n"
                    f"✅ Special Festive Gift Packaging\n"
                    f"✅ Free Local Delivery within 5 km\n\n"
                    f"📍 *Visit us:* {business_name}, {locality}\n"
                    f"📞 *WhatsApp/Call:* {contact}\n"
                    f"Happy {festival} to you and your family! 🙏"
                ),
                "opening_line": f"Iss {festival}, mithas aur khushiyan baantein {business_name} ke saath! 🪔",
                "offer_description": f"Flat {discount} on all selected festive items and special gift hampers.",
                "call_to_action": f"Order now on WhatsApp or call {contact}",
                "hashtags": [f"#{festival}2026", f"#{business_name.replace(' ', '')}", f"#{festival}Offers", "#LocalVocal", "#FestiveSeason"]
            },
            "google_business": {
                "headline": f"{festival} Dhamaka Deals at {business_name} - Flat {discount}!",
                "description": (
                    f"Celebrate {festival} in {locality} with traditional sweetness and joy! "
                    f"{business_name} brings you {discount} on all handcrafted festive specials. "
                    f"Extended festival timings: 8:00 AM - 11:00 PM. Call {contact} for quick pickup or local home delivery."
                ),
                "offer_info": f"{discount} valid throughout the {festival} festive week.",
                "call_to_action": "Order Online / Call Now",
                "business_details": f"{business_name}, {locality} | Phone: {contact}"
            },
            "instagram": {
                "headline": f"Celebrate {festival} with {business_name} ✨ Flat {discount}!",
                "caption": (
                    f"Let the celebrations begin! 🪔✨\n\n"
                    f"Add extra sweetness to your {festival} festivities with {business_name}!\n"
                    f"Enjoy an exclusive *{discount}* on our handcrafted festive collection in {locality}.\n\n"
                    f"📦 Pre-book your festive gift boxes today!\n"
                    f"📍 {locality}\n"
                    f"📞 {contact}\n\n"
                    f"Tap the link in bio to order via WhatsApp!"
                ),
                "hashtags": [f"#{festival}Celebration", f"#{business_name.replace(' ', '')}", f"#{festival}Offers", f"#{locality.split(',')[0].strip()}Food", "#FestiveVibes", "#VocalForLocal"],
                "call_to_action": "Tap link in bio to order on WhatsApp",
                "story_text": f"🪔 {festival} Mega Offer! Flat {discount} at {business_name}. Swipe up or DM to order!"
            },
            "facebook": {
                "headline": f"{festival} Special Offers at {business_name} | Up to {discount}",
                "primary_text": (
                    f"Make your {festival} celebrations unforgettable with {business_name}! 🪔\n"
                    f"Get {discount} on our freshest festive collection right in {locality}.\n"
                    f"Hurry! Limited festive stock available. Call or WhatsApp at {contact} to reserve your order."
                ),
                "description": f"Premium quality festive specialties in {locality}. Home delivery available.",
                "call_to_action": "Send WhatsApp Message",
                "suggested_objective": "MESSAGES"
            },
            "meta_strategy": {
                "target_locality": locality,
                "suggested_radius_km": 5.0,
                "audience_interests": ["Festivals", "Sweets & Desserts", "Local Shopping", "Food & Beverage", "Family Celebrations"],
                "suggested_demographics": "Men & Women age 22-60 residing within 5 km of store",
                "suggested_duration_days": 7,
                "suggested_daily_budget_inr": 500.0
            },
            "_metadata": {
                "provider": "mock",
                "model": self.model_name,
                "is_simulated": True
            }
        }
        return json.dumps(mock_response, ensure_ascii=False)

    async def check_health(self) -> Dict[str, Any]:
        return {
            "status": "online",
            "provider": "mock",
            "model": self.model_name,
            "latency_ms": 1,
            "requires_api_key": False,
            "note": "Ready for zero-cost local development."
        }
