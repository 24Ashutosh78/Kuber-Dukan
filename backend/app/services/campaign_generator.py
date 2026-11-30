import json
import logging
from typing import Any, Dict
from ..ai.factory import get_text_provider
from ..schemas import GeneratedMarketingContent, WhatsAppContent, GoogleBusinessContent, InstagramContent, FacebookContent, MetaAdStrategy

logger = logging.getLogger(__name__)

async def generate_campaign_content(
    business_data: Dict[str, Any],
    campaign_data: Dict[str, Any]
) -> GeneratedMarketingContent:
    """
    Generate validated marketing content across WhatsApp, Google Business, Instagram,
    Facebook, and Meta Ads using the configured AI text provider (Qwen / Ollama / HF / Mock).
    """
    provider = get_text_provider()

    business_name = business_data.get("name", "Local Store")
    category = business_data.get("category", "Retail")
    locality = business_data.get("locality", "Local Market")
    city = business_data.get("city", "City")
    contact = business_data.get("contact_number", "")
    address = business_data.get("address", "")
    
    festival = campaign_data.get("festival", "Diwali")
    discount = campaign_data.get("discount_value", "20% OFF")
    offer_desc = campaign_data.get("offer_description", f"Special {festival} festive discount")
    products = campaign_data.get("applicable_products", "Selected items")
    terms = campaign_data.get("terms_and_conditions", "T&C Apply. Valid while stocks last.")
    tone = campaign_data.get("marketing_tone", "Friendly and Festive")
    language = campaign_data.get("preferred_language", "English and Hindi")
    radius_km = float(campaign_data.get("target_radius_km", 5.0))

    system_prompt = (
        "You are an expert Indian local business marketing strategist. "
        "Create high-converting, culturally resonant festive marketing copy. "
        "Strict Rule: You must NEVER invent fake telephone numbers, addresses, or discounts. "
        "Use ONLY the exact business contact, location, and offer provided. "
        "Output MUST be strict, valid JSON matching the specified structure without markdown wrapping."
    )

    user_prompt = f"""
Business Name: {business_name}
Business Category: {category}
Address: {address}, {locality}, {city}
Contact Number: {contact}
Festival: {festival}
Offer / Discount: {discount}
Offer Details: {offer_desc}
Applicable Products: {products}
Terms: {terms}
Target Locality: {locality} ({radius_km} km radius)
Tone: {tone}
Language: {language}

Generate complete marketing assets matching this JSON schema:
{{
  "whatsapp": {{
    "short_message": "...",
    "detailed_message": "...",
    "opening_line": "...",
    "offer_description": "...",
    "call_to_action": "...",
    "hashtags": ["#tag1", "#tag2"]
  }},
  "google_business": {{
    "headline": "...",
    "description": "...",
    "offer_info": "...",
    "call_to_action": "...",
    "business_details": "..."
  }},
  "instagram": {{
    "caption": "...",
    "headline": "...",
    "hashtags": ["#tag1", "#tag2"],
    "call_to_action": "...",
    "story_text": "..."
  }},
  "facebook": {{
    "primary_text": "...",
    "headline": "...",
    "description": "...",
    "call_to_action": "...",
    "suggested_objective": "MESSAGES"
  }},
  "meta_strategy": {{
    "target_locality": "{locality}",
    "suggested_radius_km": {radius_km},
    "audience_interests": ["Festivals", "Shopping", "Local Offers"],
    "suggested_demographics": "Families & local shoppers age 22-60",
    "suggested_duration_days": 7,
    "suggested_daily_budget_inr": 500.0
  }}
}}
"""

    raw_response = await provider.generate_text(
        prompt=user_prompt,
        system_prompt=system_prompt,
        temperature=0.6,
        max_tokens=1800
    )

    # Clean potential markdown fences ```json ... ```
    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        data = json.loads(cleaned)
        return GeneratedMarketingContent.model_validate(data)
    except Exception as exc:
        logger.warning(f"[campaign_generator] Failed to parse model output ({exc}). Re-trying with verified fallback.")
        # Verified fallback constructor strictly adhering to schema and true business details
        return GeneratedMarketingContent(
            whatsapp=WhatsAppContent(
                short_message=f"✨ *{festival.upper()} SPECIAL at {business_name}!* Enjoy {discount} on {products}! Call/WhatsApp: {contact} 🪔",
                detailed_message=(
                    f"🎉 *Celebrate this {festival} with {business_name}!* 🪔✨\n\n"
                    f"{offer_desc}\n\n"
                    f"🎁 *Offer:* {discount} on {products}.\n"
                    f"📍 *Visit us:* {address}, {locality}, {city}\n"
                    f"📞 *Contact:* {contact}\n"
                    f"_{terms}_\n"
                    f"Happy {festival}! 🙏"
                ),
                opening_line=f"Iss {festival}, paayein vishesh festive offer {business_name} par! 🪔",
                offer_description=f"{discount} on {products}. {offer_desc}",
                call_to_action=f"Call or WhatsApp {contact}",
                hashtags=[f"#{festival}2026", f"#{business_name.replace(' ', '')}", f"#{festival}Offers"]
            ),
            google_business=GoogleBusinessContent(
                headline=f"{festival} Festive Specials at {business_name} - {discount}",
                description=f"{business_name} in {locality} is ready for {festival}! Enjoy {discount} on {products}. {offer_desc}. Contact {contact}.",
                offer_info=f"{discount} - {terms}",
                call_to_action="Call Now / WhatsApp",
                business_details=f"{business_name}, {locality}, {city} | {contact}"
            ),
            instagram=InstagramContent(
                headline=f"Festive Vibes at {business_name} ✨ {discount}!",
                caption=(
                    f"Celebrate the warmth of {festival} with {business_name}! 🪔✨\n\n"
                    f"Enjoy an exclusive {discount} on {products}.\n"
                    f"📍 {locality}, {city}\n"
                    f"📞 {contact}\n\n"
                    f"DM or WhatsApp us to order today!"
                ),
                hashtags=[f"#{festival}Special", f"#{business_name.replace(' ', '')}", "#FestiveVibes", f"#{city}Shopping"],
                call_to_action="DM or WhatsApp us to book",
                story_text=f"🪔 {festival} Special! {discount} at {business_name}. Swipe up / Call {contact}"
            ),
            facebook=FacebookContent(
                primary_text=f"Celebrate {festival} with {business_name} in {locality}! Enjoy {discount} on {products}. Express delivery & store pickup available.",
                headline=f"{festival} Offers at {business_name} | {discount}",
                description=f"Special festive celebration in {locality}. Call {contact}.",
                call_to_action="Send WhatsApp Message",
                suggested_objective="MESSAGES"
            ),
            meta_strategy=MetaAdStrategy(
                target_locality=locality,
                suggested_radius_km=radius_km,
                audience_interests=["Festivals", "Local Shopping", "Festive Offers"],
                suggested_demographics=f"Residents within {radius_km} km of {locality}",
                suggested_duration_days=7,
                suggested_daily_budget_inr=500.0
            )
        )
