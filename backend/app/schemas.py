from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    aliases: str
    unit: str
    current_stock: Decimal
    minimum_stock: Decimal
    purchase_cost: Decimal | None
    active: bool

class VoiceQuantityRequest(BaseModel):
    transcript: str

class VoiceInterpretRequest(BaseModel):
    transcript: str
    action: str = "stock_out"

class CandidateProduct(BaseModel):
    id: int
    name: str
    unit: str


class InterpretedItem(BaseModel):
    product_id: int | None
    product_name: str | None
    quantity: float | None
    unit: str | None
    action: str
    status: str
    source_text: str
    message: str
    candidate_products: list[CandidateProduct] = Field(default_factory=list)

class VoiceInterpretResponse(BaseModel):
    transcript: str
    items: list[InterpretedItem]
    ready_to_confirm: bool
    note: str

class ConfirmItem(BaseModel):
    product_id: int | None = None
    product_name: str | None = None
    quantity: Decimal = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    action: Literal["stock_in", "stock_out", "unmet_demand"]

class ConfirmTransactionRequest(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=100)
    items: list[ConfirmItem] = Field(min_length=1)

class UndoTransactionRequest(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=100)


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    aliases: str = Field(default="", max_length=500)
    unit: str = Field(min_length=1, max_length=30)
    initial_stock: Decimal = Field(default=Decimal("0"), ge=0)
    minimum_stock: Decimal = Field(default=Decimal("0"), ge=0)
    purchase_cost: Decimal | None = Field(default=None, ge=0)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    aliases: str | None = Field(default=None, max_length=500)
    unit: str | None = Field(default=None, min_length=1, max_length=30)
    minimum_stock: Decimal | None = Field(default=None, ge=0)
    purchase_cost: Decimal | None = Field(default=None, ge=0)
    active: bool | None = None

# ==============================================================================
# Multi-Tenant Marketing Studio Schemas
# ==============================================================================

class BusinessBase(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    category: str = Field(default="Retail & Grocery", max_length=80)
    description: str | None = Field(default=None, max_length=1000)
    logo_url: str | None = None
    address: str = Field(min_length=3, max_length=255)
    city: str = Field(min_length=2, max_length=100)
    locality: str = Field(min_length=2, max_length=120)
    contact_number: str = Field(min_length=5, max_length=30)
    website: str | None = None
    preferred_language: str = Field(default="English and Hindi", max_length=50)
    brand_colors: str = Field(default="#173c40,#d7f36b")
    brand_fonts: str = Field(default="Manrope, DM Sans")

class BusinessCreate(BusinessBase):
    pass

class BusinessUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    description: str | None = None
    logo_url: str | None = None
    address: str | None = None
    city: str | None = None
    locality: str | None = None
    contact_number: str | None = None
    website: str | None = None
    preferred_language: str | None = None
    brand_colors: str | None = None
    brand_fonts: str | None = None

class BusinessOut(BusinessBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime | None = None

class ConnectedAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    business_id: int
    platform: str
    account_id: str
    account_name: str
    status: str
    created_at: datetime | None = None

class CampaignCreate(BaseModel):
    business_id: int
    name: str = Field(min_length=2, max_length=150)
    festival: str = Field(min_length=2, max_length=80)
    start_date: str | None = None
    end_date: str | None = None
    target_locality: str = Field(min_length=2, max_length=150)
    target_radius_km: float = Field(default=5.0, ge=0.5, le=50.0)
    preferred_language: str = Field(default="English and Hindi")
    offer_type: str = Field(default="percentage_discount")
    discount_value: str = Field(default="20%")
    offer_description: str = Field(min_length=5, max_length=500)
    applicable_products: str = Field(min_length=2, max_length=500)
    terms_and_conditions: str | None = None
    poster_style: str = Field(default="Premium festive")  # Premium festive, Modern minimal, Traditional Indian festive
    visual_theme: str = Field(default="Golden Diyas & Sparkles")
    image_orientation: str = Field(default="portrait")
    logo_placement: str = Field(default="top_center")
    marketing_tone: str = Field(default="Friendly and Festive")

class CampaignUpdate(BaseModel):
    name: str | None = None
    status: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    target_locality: str | None = None
    target_radius_km: float | None = None
    discount_value: str | None = None
    offer_description: str | None = None
    applicable_products: str | None = None
    terms_and_conditions: str | None = None
    poster_style: str | None = None
    visual_theme: str | None = None

class WhatsAppContent(BaseModel):
    short_message: str
    detailed_message: str
    opening_line: str
    offer_description: str
    call_to_action: str
    hashtags: list[str] = Field(default_factory=list)

class GoogleBusinessContent(BaseModel):
    headline: str
    description: str
    offer_info: str
    call_to_action: str
    business_details: str

class InstagramContent(BaseModel):
    caption: str
    headline: str
    hashtags: list[str] = Field(default_factory=list)
    call_to_action: str
    story_text: str

class FacebookContent(BaseModel):
    primary_text: str
    headline: str
    description: str
    call_to_action: str
    suggested_objective: str = "AWARENESS"

class MetaAdStrategy(BaseModel):
    target_locality: str
    suggested_radius_km: float
    audience_interests: list[str] = Field(default_factory=list)
    suggested_demographics: str
    suggested_duration_days: int = 7
    suggested_daily_budget_inr: float = 500.0

class GeneratedMarketingContent(BaseModel):
    whatsapp: WhatsAppContent
    google_business: GoogleBusinessContent
    instagram: InstagramContent
    facebook: FacebookContent
    meta_strategy: MetaAdStrategy

class CampaignContentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    campaign_id: int
    business_id: int
    whatsapp_short: str
    whatsapp_detailed: str
    whatsapp_cta: str
    google_headline: str
    google_description: str
    google_cta: str
    instagram_caption: str
    instagram_headline: str
    instagram_hashtags: str
    instagram_story: str
    facebook_primary: str
    facebook_headline: str
    facebook_description: str
    facebook_cta: str
    meta_strategy_json: str

class CampaignCreativeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    campaign_id: int
    business_id: int
    prompt: str
    template_name: str
    background_url: str
    story_url: str
    feed_url: str
    google_url: str
    high_res_url: str
    status: str

class CampaignOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    business_id: int
    name: str
    festival: str
    status: str
    start_date: str | None = None
    end_date: str | None = None
    target_locality: str
    target_radius_km: float
    preferred_language: str
    offer_type: str
    discount_value: str
    offer_description: str
    applicable_products: str
    terms_and_conditions: str | None = None
    poster_style: str
    visual_theme: str
    image_orientation: str
    logo_placement: str
    marketing_tone: str
    created_at: datetime | None = None
    content: CampaignContentOut | None = None
    creative: CampaignCreativeOut | None = None

class CampaignApprovalRequest(BaseModel):
    approved_platforms: list[str] = Field(default=["whatsapp", "google_business", "meta_instagram", "meta_facebook"])
    notes: str | None = None

class PublishCampaignRequest(BaseModel):
    platforms: list[str] = Field(default=["whatsapp", "google_business", "meta_instagram", "meta_facebook"])

class ScheduleCampaignRequest(BaseModel):
    scheduled_at: datetime
    platforms: list[str] = Field(default=["whatsapp", "google_business", "meta_instagram", "meta_facebook"])

    