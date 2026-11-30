from sqlalchemy import (
    Column, Integer, String, Numeric, Boolean, DateTime, ForeignKey,
    UniqueConstraint, func
)
from sqlalchemy.orm import relationship
from .database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True, index=True)
    aliases = Column(String(500), nullable=False, default="")
    unit = Column(String(30), nullable=False, default="unit")
    current_stock = Column(Numeric(12, 3), nullable=False, default=0)
    minimum_stock = Column(Numeric(12, 3), nullable=False, default=0)
    purchase_cost = Column(Numeric(12, 2), nullable=True)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class StockTransaction(Base):
    __tablename__ = "stock_transactions"

    id = Column(Integer, primary_key=True, index=True)
    idempotency_key = Column(String(100), nullable=False, unique=True, index=True)
    status = Column(String(20), nullable=False, default="confirmed")
    reversal_of_id = Column(Integer, ForeignKey("stock_transactions.id"), nullable=True, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class StockMovement(Base):
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("stock_transactions.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    movement_type = Column(String(20), nullable=False)  # stock_in or stock_out
    quantity = Column(Numeric(12, 3), nullable=False)
    unit = Column(String(30), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    product = relationship("Product")

class CustomerDemand(Base):
    __tablename__ = "customer_demand"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("stock_transactions.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True, index=True)
    product_name = Column(String(120), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    unit = Column(String(30), nullable=False)
    reversed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(60), unique=True, index=True, nullable=False)
    transaction_id = Column(Integer, ForeignKey("stock_transactions.id"), nullable=True)
    customer_name = Column(String(120), nullable=False, default="Walk-in Customer")
    customer_phone = Column(String(30), nullable=True)
    subtotal = Column(Numeric(12, 2), nullable=False)
    discount_amount = Column(Numeric(12, 2), nullable=False, default=0)
    grand_total = Column(Numeric(12, 2), nullable=False)
    payment_mode = Column(String(30), nullable=False, default="Cash")
    items_json = Column(String(3000), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# ==============================================================================
# Multi-Tenant Festival Marketing Studio Models
# ==============================================================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(120), unique=True, index=True, nullable=False)
    name = Column(String(120), nullable=False)
    role = Column(String(30), nullable=False, default="owner")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Business(Base):
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    category = Column(String(80), nullable=False, default="Retail & Grocery")
    description = Column(String(1000), nullable=True)
    logo_url = Column(String(500), nullable=True)
    address = Column(String(255), nullable=False)
    city = Column(String(100), nullable=False)
    locality = Column(String(120), nullable=False)
    contact_number = Column(String(30), nullable=False)
    website = Column(String(255), nullable=True)
    preferred_language = Column(String(30), nullable=False, default="English and Hindi")
    brand_colors = Column(String(100), nullable=False, default="#173c40,#d7f36b")
    brand_fonts = Column(String(100), nullable=False, default="Manrope, DM Sans")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class BusinessMember(Base):
    __tablename__ = "business_members"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(30), nullable=False, default="member")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ConnectedAccount(Base):
    __tablename__ = "connected_accounts"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(String(40), nullable=False)  # whatsapp, google_business, meta_facebook, meta_instagram
    account_id = Column(String(120), nullable=False)
    account_name = Column(String(150), nullable=False)
    access_token_enc = Column(String(500), nullable=True)
    refresh_token_enc = Column(String(500), nullable=True)
    status = Column(String(30), nullable=False, default="connected")  # connected, expired, disconnected
    metadata_json = Column(String(2000), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    festival = Column(String(80), nullable=False)
    status = Column(String(30), nullable=False, default="DRAFT")
    # Lifecycle: DRAFT, GENERATING, GENERATED, REVIEW_REQUIRED, APPROVED, SCHEDULED, PUBLISHING, PUBLISHED, FAILED, CANCELLED, PARTIALLY_PUBLISHED
    start_date = Column(String(30), nullable=True)
    end_date = Column(String(30), nullable=True)
    target_locality = Column(String(150), nullable=False)
    target_radius_km = Column(Numeric(5, 2), nullable=False, default=5.0)
    preferred_language = Column(String(50), nullable=False, default="English and Hindi")
    offer_type = Column(String(50), nullable=False, default="percentage_discount")
    discount_value = Column(String(50), nullable=False, default="20%")
    offer_description = Column(String(500), nullable=False)
    applicable_products = Column(String(500), nullable=False)
    terms_and_conditions = Column(String(500), nullable=True)
    poster_style = Column(String(50), nullable=False, default="Premium festive")  # Premium festive, Modern minimal, Traditional Indian festive
    visual_theme = Column(String(80), nullable=False, default="Golden Diyas & Sparkles")
    image_orientation = Column(String(30), nullable=False, default="portrait")  # portrait, square, landscape
    logo_placement = Column(String(30), nullable=False, default="top_center")  # top_center, top_left, bottom_center
    marketing_tone = Column(String(50), nullable=False, default="Friendly and Festive")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class CampaignContent(Base):
    __tablename__ = "campaign_content"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    # WhatsApp
    whatsapp_short = Column(String(1000), nullable=False)
    whatsapp_detailed = Column(String(2500), nullable=False)
    whatsapp_cta = Column(String(150), nullable=False)
    # Google Business
    google_headline = Column(String(150), nullable=False)
    google_description = Column(String(1500), nullable=False)
    google_cta = Column(String(100), nullable=False)
    # Instagram
    instagram_caption = Column(String(2000), nullable=False)
    instagram_headline = Column(String(150), nullable=False)
    instagram_hashtags = Column(String(500), nullable=False)
    instagram_story = Column(String(500), nullable=False)
    # Facebook
    facebook_primary = Column(String(2000), nullable=False)
    facebook_headline = Column(String(150), nullable=False)
    facebook_description = Column(String(1000), nullable=False)
    facebook_cta = Column(String(100), nullable=False)
    # Meta Ad Strategy (JSON)
    meta_strategy_json = Column(String(2000), nullable=False)
    raw_model_output = Column(String(5000), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class CampaignCreative(Base):
    __tablename__ = "campaign_creatives"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt = Column(String(1000), nullable=False)
    template_name = Column(String(50), nullable=False, default="Premium festive")
    background_url = Column(String(500), nullable=False)
    story_url = Column(String(500), nullable=False)     # 1080x1920
    feed_url = Column(String(500), nullable=False)      # 1080x1350
    google_url = Column(String(500), nullable=False)    # 1200x900
    high_res_url = Column(String(500), nullable=False)
    status = Column(String(30), nullable=False, default="completed")
    metadata_json = Column(String(2000), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class PublishingJob(Base):
    __tablename__ = "publishing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(String(40), nullable=False)  # whatsapp, google_business, meta_instagram, meta_facebook
    status = Column(String(30), nullable=False, default="pending")  # pending, running, completed, failed
    idempotency_key = Column(String(100), unique=True, index=True, nullable=False)
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    executed_at = Column(DateTime(timezone=True), nullable=True)
    external_post_id = Column(String(150), nullable=True)
    error_message = Column(String(1000), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class PublishingLog(Base):
    __tablename__ = "publishing_logs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("publishing_jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(String(40), nullable=False)
    action = Column(String(60), nullable=False)
    status = Column(String(30), nullable=False)
    response_json = Column(String(2000), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class CampaignApproval(Base):
    __tablename__ = "campaign_approvals"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    approved_by_user = Column(String(120), nullable=False)
    platforms_approved_json = Column(String(500), nullable=False)
    notes = Column(String(500), nullable=True)
    approved_at = Column(DateTime(timezone=True), server_default=func.now())

class CustomerContact(Base):
    __tablename__ = "customer_contacts"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    phone = Column(String(30), nullable=False)
    email = Column(String(120), nullable=True)
    tags = Column(String(200), nullable=True)
    opt_in = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class MessageTemplate(Base):
    __tablename__ = "message_templates"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(String(40), nullable=False)
    template_name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False, default="MARKETING")
    language = Column(String(30), nullable=False, default="en_US")
    content = Column(String(1500), nullable=False)
    status = Column(String(30), nullable=False, default="APPROVED")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
