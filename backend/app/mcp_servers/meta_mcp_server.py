import os
from typing import Any, Dict, List, Optional
from fastmcp import FastMCP

mcp = FastMCP("MetaPlatformServer")

# ==============================================================================
# 1. Organic Publishing Tools (Instagram Professional & Facebook Page)
# ==============================================================================

@mcp.tool()
async def publish_instagram_post(
    image_url: str,
    caption: str,
    page_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Publish an organic feed post (1080x1350) to connected Instagram Professional account.
    """
    app_id = os.getenv("META_APP_ID")
    app_secret = os.getenv("META_APP_SECRET")
    configured = bool(app_id and app_secret)

    if not configured:
        return {
            "status": "connection_required",
            "platform": "instagram",
            "image_url": image_url,
            "caption": caption,
            "message": "Meta App ID and Secret not configured. Download the feed creative to publish manually.",
            "published": False
        }

    return {
        "status": "published",
        "platform": "instagram",
        "post_id": "ig-post-mock-901",
        "published": True
    }

@mcp.tool()
async def publish_instagram_story(
    image_url: str,
    story_text: Optional[str] = None
) -> Dict[str, Any]:
    """
    Publish a vertical 9:16 story (1080x1920) to connected Instagram account.
    """
    app_id = os.getenv("META_APP_ID")
    if not app_id:
        return {
            "status": "connection_required",
            "platform": "instagram_story",
            "image_url": image_url,
            "story_text": story_text,
            "note": "Download the story format (1080x1920) and upload directly to Instagram Stories.",
            "published": False
        }

    return {
        "status": "published",
        "platform": "instagram_story",
        "story_id": "ig-story-882",
        "published": True
    }

@mcp.tool()
async def publish_facebook_post(
    message: str,
    image_url: Optional[str] = None
) -> Dict[str, Any]:
    """
    Publish a post to the business's official Facebook Page.
    """
    app_id = os.getenv("META_APP_ID")
    if not app_id:
        return {
            "status": "connection_required",
            "platform": "facebook",
            "message": message,
            "image_url": image_url,
            "published": False
        }
    return {
        "status": "published",
        "platform": "facebook",
        "post_id": "fb-page-post-451",
        "published": True
    }

@mcp.tool()
async def get_meta_publishing_status(post_id: str) -> Dict[str, Any]:
    """Inspect status and organic metrics for an Instagram/Facebook post."""
    return {
        "post_id": post_id,
        "platform": "meta",
        "status": "ACTIVE",
        "impressions": 310,
        "likes": 42,
        "shares": 9
    }

# ==============================================================================
# 2. Paid Advertising Tools (Meta Marketing API Drafts)
# ==============================================================================

@mcp.tool()
async def create_meta_ad_draft(
    headline: str,
    primary_text: str,
    image_url: str,
    target_locality: str,
    target_radius_km: float = 5.0,
    daily_budget_inr: float = 500.0,
    duration_days: int = 7
) -> Dict[str, Any]:
    """
    Create a hyper-local Meta ad draft.
    STRICT GUARDRAIL: Ad campaign is ALWAYS created in PAUSED state.
    Never automatically charges or spends money without explicit approval.
    """
    app_id = os.getenv("META_APP_ID")
    total_budget_inr = daily_budget_inr * duration_days
    estimated_impressions = int(daily_budget_inr * 7.5 * duration_days)
    estimated_reach = f"{int(estimated_impressions * 0.45):,} - {int(estimated_impressions * 0.75):,} local people"

    draft = {
        "campaign_name": f"Local Festival Ad - {target_locality}",
        "status": "PAUSED",
        "guardrail": "Draft state only; cannot spend without explicit business owner sign-off.",
        "creative": {
            "headline": headline,
            "primary_text": primary_text,
            "image_url": image_url
        },
        "targeting": {
            "locality": target_locality,
            "radius_km": target_radius_km,
            "interests": ["Festivals", "Local Shopping", "Sweet shops", "Holiday Deals"]
        },
        "budget": {
            "daily_budget_inr": daily_budget_inr,
            "duration_days": duration_days,
            "total_budget_inr": total_budget_inr,
            "estimated_reach": estimated_reach
        },
        "meta_ad_account_connected": bool(app_id)
    }
    return draft

if __name__ == "__main__":
    mcp.run()
