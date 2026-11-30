import os
import json
import logging
from typing import Any, Dict, List, Optional
from fastmcp import FastMCP
from ..services.campaign_generator import generate_campaign_content
from ..services.poster_generator import compose_festival_poster
from ..ai.factory import get_image_provider

logger = logging.getLogger(__name__)

mcp = FastMCP("FestivalDesignServer")

@mcp.tool()
async def generate_marketing_content(
    business_name: str,
    business_category: str,
    locality: str,
    city: str,
    contact_number: str,
    festival: str,
    discount_value: str,
    offer_description: str,
    applicable_products: str,
    marketing_tone: str = "Friendly and Festive",
    preferred_language: str = "English and Hindi",
    target_radius_km: float = 5.0
) -> Dict[str, Any]:
    """
    Generate professional festival marketing content across WhatsApp, Google Business,
    Instagram, Facebook, and Meta Ads using open-source models.
    """
    business_data = {
        "name": business_name,
        "category": business_category,
        "locality": locality,
        "city": city,
        "contact_number": contact_number
    }
    campaign_data = {
        "festival": festival,
        "discount_value": discount_value,
        "offer_description": offer_description,
        "applicable_products": applicable_products,
        "marketing_tone": marketing_tone,
        "preferred_language": preferred_language,
        "target_radius_km": target_radius_km
    }
    result = await generate_campaign_content(business_data, campaign_data)
    return result.model_dump()

@mcp.tool()
async def generate_festival_background(
    festival: str,
    style: str = "Premium festive",
    prompt_details: str = "",
    width: int = 1080,
    height: int = 1080
) -> Dict[str, Any]:
    """
    Generate a high-resolution festival visual background using FLUX.1-schnell / SDXL / Mock.
    Reserves central typography space for poster layout.
    """
    provider = get_image_provider()
    bg_bytes = await provider.generate_background(
        prompt=prompt_details,
        festival=festival,
        style=style,
        width=width,
        height=height
    )
    return {
        "status": "success",
        "festival": festival,
        "style": style,
        "dimensions": f"{width}x{height}",
        "bytes_count": len(bg_bytes),
        "provider": provider.model_name
    }

@mcp.tool()
async def create_promotional_poster(
    campaign_id: str,
    business_name: str,
    locality: str,
    city: str,
    contact_number: str,
    festival: str,
    discount_value: str,
    offer_description: str,
    applicable_products: str,
    poster_style: str = "Premium festive",
    terms_and_conditions: str = "T&C Apply · Valid for a limited period"
) -> Dict[str, Any]:
    """
    Compose and export a complete multi-format festival poster with accurate typography,
    branding, and hierarchy in 4 production formats (Story, Feed, Google, High-Res).
    """
    business_data = {
        "name": business_name,
        "locality": locality,
        "city": city,
        "contact_number": contact_number
    }
    campaign_data = {
        "festival": festival,
        "discount_value": discount_value,
        "offer_description": offer_description,
        "applicable_products": applicable_products,
        "poster_style": poster_style,
        "terms_and_conditions": terms_and_conditions
    }
    assets = await compose_festival_poster(business_data, campaign_data, campaign_id)
    return {
        "status": "success",
        "campaign_id": campaign_id,
        "assets": assets,
        "exported_formats": [
            "Instagram Story / WhatsApp Status (1080x1920)",
            "Instagram Feed (1080x1350)",
            "Google Business Creative (1200x900)",
            "High-Resolution Master"
        ]
    }

@mcp.tool()
async def edit_promotional_poster(
    campaign_id: str,
    business_name: str,
    locality: str,
    city: str,
    contact_number: str,
    festival: str,
    discount_value: str,
    offer_description: str,
    applicable_products: str,
    new_poster_style: str
) -> Dict[str, Any]:
    """
    Re-render poster with updated style, template, or promotional text.
    """
    return await create_promotional_poster(
        campaign_id=campaign_id,
        business_name=business_name,
        locality=locality,
        city=city,
        contact_number=contact_number,
        festival=festival,
        discount_value=discount_value,
        offer_description=offer_description,
        applicable_products=applicable_products,
        poster_style=new_poster_style
    )

@mcp.tool()
async def resize_promotional_poster(
    campaign_id: str,
    target_format: str
) -> Dict[str, Any]:
    """
    Retrieve specific aspect-ratio poster (story, feed, google_creative, high_res).
    """
    base_url = f"/static/posters/{campaign_id}"
    formats = {
        "story": f"{base_url}/story_1080x1920.png",
        "feed": f"{base_url}/feed_1080x1350.png",
        "google_creative": f"{base_url}/google_1200x900.png",
        "high_res": f"{base_url}/high_res.png"
    }
    url = formats.get(target_format.lower(), formats["feed"])
    return {
        "campaign_id": campaign_id,
        "format": target_format,
        "image_url": url,
        "all_formats": formats
    }

@mcp.tool()
async def get_poster_details(campaign_id: str) -> Dict[str, Any]:
    """
    Inspect existing poster files and metadata for a campaign.
    """
    poster_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "static", "posters", str(campaign_id)))
    exists = os.path.isdir(poster_dir)
    files = os.listdir(poster_dir) if exists else []
    return {
        "campaign_id": campaign_id,
        "exists_on_disk": exists,
        "file_count": len(files),
        "files": files,
        "public_base_url": f"/static/posters/{campaign_id}"
    }

if __name__ == "__main__":
    mcp.run()
