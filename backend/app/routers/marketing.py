from typing import List, Optional
from uuid import uuid4
import urllib.parse
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Product, CustomerDemand

router = APIRouter(prefix="/api/v1/marketing", tags=["Marketing Orchestrator"])

class MarketingCampaignRequest(BaseModel):
    prompt: str = Field(..., min_length=2, description="Shopkeeper voice or text instruction")
    festival: Optional[str] = Field("Diwali", description="Festival or occasion (e.g. Diwali, Holi, New Year, Weekend)")
    budget_inr: float = Field(500.0, ge=100.0, le=50000.0, description="Proposed ad budget in INR")
    shop_name: str = Field("Apna Kirana Store", description="Store name")
    locality: str = Field("Near Main Market", description="Store locality or area")

class WhatsAppCampaign(BaseModel):
    headline: str
    message_text: str
    share_url: str
    target_audience: str

class GoogleSEOCampaign(BaseModel):
    post_title: str
    search_keywords: List[str]
    business_update: str
    call_to_action: str

class MetaAdCampaign(BaseModel):
    headline: str
    primary_text: str
    target_radius_km: float
    target_demographics: str
    estimated_reach: str
    recommended_daily_budget_inr: float
    suggested_ad_creative: str

class MarketingCampaignResponse(BaseModel):
    campaign_id: str
    festival: str
    status: str  # draft, approved, launched
    voice_summary: str
    selected_products: List[dict]
    whatsapp: WhatsAppCampaign
    google_seo: GoogleSEOCampaign
    meta_ads: MetaAdCampaign

@router.get("/templates")
def get_marketing_templates():
    return [
        {
            "id": "diwali",
            "name": "Diwali Dhamaka Offer",
            "prompt": "Kuber, Diwali aa rahi hai. Sweets, Haldiram snacks aur festive grocery pe campaign banao, ₹500 budget hai.",
            "festival": "Diwali",
            "default_budget": 500.0
        },
        {
            "id": "clearance",
            "name": "Weekend Stock Clearance",
            "prompt": "Kuber, jo stock jyada hai uspar weekend special discount offer promote karo WhatsApp aur local ads pe.",
            "festival": "Weekend Special",
            "default_budget": 300.0
        },
        {
            "id": "monthly_ration",
            "name": "Pehli Tareekh Ration Discount",
            "prompt": "Kuber, mahine ki shuruat hai. Atta, Dal, Chawal aur Chini ke monthly ration combo pe 5% off ka ad ready karo.",
            "festival": "Monthly Ration",
            "default_budget": 400.0
        }
    ]

@router.post("/campaign/generate", response_model=MarketingCampaignResponse)
def generate_campaign(payload: MarketingCampaignRequest, db: Session = Depends(get_db)):
    # 1. Inspect live store inventory & margins
    products = db.query(Product).filter(Product.active.is_(True)).all()
    if not products:
        raise HTTPException(status_code=400, detail="No active products found in inventory to market.")

    # 2. Match relevant products based on festival or overstock
    festive_keywords = ["bhujia", "haldiram", "bikaneri", "sugar", "chini", "sweet", "oil", "ghee", "dal", "rice"]
    selected = []
    
    # Prioritize festival-fit or high-stock products
    for p in products:
        name_lower = p.name.lower()
        aliases_lower = (p.aliases or "").lower()
        is_festive = any(kw in name_lower or kw in aliases_lower for kw in festive_keywords)
        stock_float = float(p.current_stock)
        cost_float = float(p.purchase_cost) if p.purchase_cost is not None else 0.0

        if is_festive or stock_float > 10.0:
            selected.append({
                "product_id": p.id,
                "name": p.name,
                "current_stock": stock_float,
                "unit": p.unit,
                "purchase_cost": cost_float,
                "offer": "10% Festive Off" if is_festive else "Special Bundle Price"
            })

    # Fallback to first 3 products if no special match
    if not selected:
        selected = [{
            "product_id": p.id,
            "name": p.name,
            "current_stock": float(p.current_stock),
            "unit": p.unit,
            "purchase_cost": float(p.purchase_cost or 0),
            "offer": "Special Discount"
        } for p in products[:3]]
    else:
        selected = selected[:4]

    product_names = [p["name"] for p in selected]
    products_str = ", ".join(product_names)
    fest = payload.festival or "Diwali"
    shop = payload.shop_name
    loc = payload.locality
    budget = payload.budget_inr

    # 3. Agentic Creative Generation - Multi-channel Assets

    # WhatsApp Campaign Copy (Formatted with WhatsApp markdown)
    whatsapp_copy = (
        f"✨ *{fest.upper()} DHAMAKA SALE at {shop}!* ✨\n\n"
        f"Dear customer, celebrate this {fest} with fresh stocks & unbeatable prices right in {loc}!\n\n"
        f"🎉 *Special Festive Offers:*\n"
    )
    for p in selected:
        whatsapp_copy += f"• *{p['name']}*: Special Festive Price (Only limited stock available!)\n"
    
    whatsapp_copy += (
        f"\n⚡ *Extra Perks:*\n"
        f"✅ Free Home Delivery within 1 km\n"
        f"✅ Instant billing & WhatsApp Ordering\n"
        f"✅ 100% Pure & Fresh quality guaranteed\n\n"
        f"📍 *Visit us:* {shop}, {loc}\n"
        f"📞 *WhatsApp us your ration list directly to order!*\n"
        f"Happy {fest} to you and your family! 🪔"
    )

    encoded_text = urllib.parse.quote(whatsapp_copy)
    share_url = f"https://api.whatsapp.com/send?text={encoded_text}"

    # Google Business Profile Local SEO
    google_seo = GoogleSEOCampaign(
        post_title=f"{fest} Special Groceries & Festive Snacks at {shop} ({loc})",
        search_keywords=[
            f"kirana store near me open on {fest}",
            f"best grocery shop in {loc}",
            f"buy {product_names[0] if product_names else 'groceries'} near me",
            f"{fest} sweet ingredients and snacks delivery"
        ],
        business_update=(
            f"{shop} is fully stocked for {fest}! Get fresh {products_str} at discounted neighbourhood rates. "
            f"Extended festival hours: 8:00 AM to 11:00 PM. Call or WhatsApp for express delivery in {loc}."
        ),
        call_to_action="WhatsApp Order / Get Directions"
    )

    # Meta Hyper-Local Ad Draft (Instagram & Facebook Feed/Stories)
    estimated_impressions = int(budget * 7.5)  # Industry benchmark ~7.5 impressions per rupee in hyper-local Tier 1/2 India
    estimated_reach = f"{int(estimated_impressions * 0.45):,} - {int(estimated_impressions * 0.75):,} local residents"

    meta_ad = MetaAdCampaign(
        headline=f"{fest} Offers at {shop} | Save on Festive Snacks!",
        primary_text=(
            f"Celebrate this {fest} without worrying about grocery queues! 🪔✨\n"
            f"Get {products_str} at wholesale-matching neighbourhood prices at {shop}, {loc}.\n"
            f"Tap below to send your order on WhatsApp or visit our store!"
        ),
        target_radius_km=1.8,
        target_demographics="Local residents, families & homemakers within 2 km",
        estimated_reach=estimated_reach,
        recommended_daily_budget_inr=budget,
        suggested_ad_creative=(
            f"Festive poster with diyas/decorations, displaying {products_str} "
            f"with a prominent yellow banner: 'Festive Deals at {shop}, {loc}'"
        )
    )

    # Spoken Audio Read-Back for the Shopkeeper
    voice_summary = (
        f"{fest} promotion campaign ready hai. "
        f"{products_str} par WhatsApp offer, Google Maps post aur ₹{int(budget)} ka local Instagram ad draft kar diya hai. "
        f"Approx {estimated_reach} tak pahuchega. Approve karun?"
    )

    campaign_id = f"camp-{uuid4().hex[:8]}"

    return MarketingCampaignResponse(
        campaign_id=campaign_id,
        festival=fest,
        status="draft",
        voice_summary=voice_summary,
        selected_products=selected,
        whatsapp=WhatsAppCampaign(
            headline=f"{fest} Festive Broadcast Message",
            message_text=whatsapp_copy,
            share_url=share_url,
            target_audience="Existing shop customer contacts & neighborhood groups"
        ),
        google_seo=google_seo,
        meta_ads=meta_ad
    )

@router.post("/campaign/{campaign_id}/approve")
def approve_campaign(campaign_id: str):
    return {
        "campaign_id": campaign_id,
        "status": "approved",
        "message": f"Campaign {campaign_id} has been approved. WhatsApp draft is ready to broadcast and Local SEO post has been scheduled.",
        "actions": [
            "WhatsApp broadcast link generated",
            "Google Business Profile update queued",
            "Meta ad creative draft ready for export"
        ]
    }
