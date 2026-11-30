import os
import pytest
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app
from app.models import Business, Campaign, CampaignContent, CampaignCreative
from app.ai.factory import get_text_provider, get_image_provider
from app.ai.providers.mock_text_provider import MockTextProvider
from app.ai.providers.mock_image_provider import MockImageProvider
from app.services.campaign_generator import generate_campaign_content
from app.services.poster_generator import compose_festival_poster
from app.mcp_servers import (
    design_mcp_server,
    whatsapp_mcp_server,
    google_business_mcp_server,
    meta_mcp_server
)

# Setup in-memory SQLite test database
TEST_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


# ==============================================================================
# 1. AI Provider Suite Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_mock_text_provider():
    provider = MockTextProvider()
    assert "qwen" in provider.model_name

    prompt = "Generate festival marketing for sweet shop"
    result_text = await provider.generate_text(prompt)
    assert "whatsapp" in result_text
    assert "google_business" in result_text
    assert "instagram" in result_text
    assert "facebook" in result_text
    assert "meta_strategy" in result_text


@pytest.mark.asyncio
async def test_mock_image_provider():
    provider = MockImageProvider()
    assert "flux" in provider.model_name

    img_bytes = await provider.generate_background(
        prompt="Golden bokeh diyas",
        festival="Diwali",
        style="Premium festive",
        width=400,
        height=400
    )
    assert len(img_bytes) > 0

    # Verify PNG bytes can be read by Pillow
    import io
    img = Image.open(io.BytesIO(img_bytes))
    assert img.size == (400, 400)
    assert img.format == "PNG"


def test_provider_factory():
    text_p = get_text_provider()
    image_p = get_image_provider()
    assert text_p is not None
    assert image_p is not None


# ==============================================================================
# 2. Campaign Generator Service Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_campaign_generator_service():
    business_data = {
        "name": "Sharma Sweets",
        "category": "Sweet Shop",
        "locality": "Bank More",
        "city": "Dhanbad",
        "contact_number": "9876543210"
    }
    campaign_data = {
        "festival": "Diwali",
        "discount_value": "20% OFF",
        "offer_description": "20% discount on premium Kaju Katli and Motichoor Ladoos",
        "applicable_products": "Kaju Katli, Motichoor Ladoo, Gulab Jamun",
        "marketing_tone": "Warm, Friendly and Festive",
        "preferred_language": "English and Hindi",
        "target_radius_km": 5.0
    }

    content = await generate_campaign_content(business_data, campaign_data)

    # Validate WhatsApp
    assert content.whatsapp.short_message
    assert content.whatsapp.detailed_message
    assert content.whatsapp.call_to_action
    assert "9876543210" in content.whatsapp.call_to_action or "Sharma Sweets" in content.whatsapp.detailed_message

    # Validate Google Business
    assert content.google_business.headline
    assert content.google_business.description
    assert content.google_business.call_to_action

    # Validate Instagram & Facebook
    assert content.instagram.caption
    assert len(content.instagram.hashtags) > 0
    assert content.facebook.headline
    assert content.facebook.primary_text

    # Validate Meta Ad Strategy
    assert "Bank More" in content.meta_strategy.target_locality
    assert content.meta_strategy.suggested_daily_budget_inr >= 200
    assert content.meta_strategy.suggested_radius_km == 5.0


# ==============================================================================
# 3. Poster Generator Service Tests (All 4 formats & templates)
# ==============================================================================

@pytest.mark.asyncio
async def test_poster_generator_service():
    business_data = {
        "name": "Sharma Sweets",
        "locality": "Bank More",
        "city": "Dhanbad",
        "contact_number": "9876543210"
    }
    campaign_data = {
        "festival": "Diwali",
        "discount_value": "20% OFF",
        "offer_description": "Special Festive Sweet Hampers",
        "applicable_products": "Kaju Katli & Dry Fruit Boxes",
        "poster_style": "Premium festive",
        "terms_and_conditions": "Valid till stocks last · T&C apply"
    }

    assets = await compose_festival_poster(business_data, campaign_data, "test_camp_001")

    # Verify all 4 required formats are present
    assert "story_url" in assets
    assert "feed_url" in assets
    assert "google_url" in assets
    assert "high_res_url" in assets

    # Verify paths exist on disk
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "posters"))
    story_path = os.path.join(base_dir, "test_camp_001", "story_1080x1920.png")
    feed_path = os.path.join(base_dir, "test_camp_001", "feed_1080x1350.png")
    google_path = os.path.join(base_dir, "test_camp_001", "google_1200x900.png")

    assert os.path.exists(story_path)
    assert os.path.exists(feed_path)
    assert os.path.exists(google_path)

    # Verify dimensions
    story_img = Image.open(story_path)
    feed_img = Image.open(feed_path)
    google_img = Image.open(google_path)

    assert story_img.size == (1080, 1920)
    assert feed_img.size == (1080, 1350)
    assert google_img.size == (1200, 900)


@pytest.mark.asyncio
async def test_poster_generator_templates():
    business_data = {
        "name": "Patel Groceries",
        "locality": "Navrangpura",
        "city": "Ahmedabad",
        "contact_number": "9123456789"
    }
    campaign_data = {
        "festival": "Holi",
        "discount_value": "Buy 2 Get 1",
        "offer_description": "Organic Colors & Thandai Packs",
        "applicable_products": "Gulal, Pichkari, Thandai",
        "terms_and_conditions": "Limited stock"
    }

    # Test Modern minimal template
    campaign_data["poster_style"] = "Modern minimal"
    assets_modern = await compose_festival_poster(business_data, campaign_data, "test_camp_mod")
    assert "story_url" in assets_modern

    # Test Traditional Indian template
    campaign_data["poster_style"] = "Traditional Indian festive"
    assets_trad = await compose_festival_poster(business_data, campaign_data, "test_camp_trad")
    assert "story_url" in assets_trad


# ==============================================================================
# 4. FastMCP Server Tool Execution Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_design_mcp_tools():
    # 1. generate_marketing_content
    res = await design_mcp_server.generate_marketing_content(
        business_name="Gupta Electronics",
        business_category="Electronics",
        locality="Sector 18",
        city="Noida",
        contact_number="9988776655",
        festival="Diwali",
        discount_value="Up to 40% OFF",
        offer_description="Special discounts on Home Appliances and Smart TVs",
        applicable_products="Smart TVs, Washing Machines"
    )
    assert "whatsapp" in res
    assert "instagram" in res

    # 2. generate_festival_background
    bg_res = await design_mcp_server.generate_festival_background(
        festival="Diwali",
        style="Premium festive",
        width=200,
        height=200
    )
    assert bg_res["status"] == "success"
    assert bg_res["dimensions"] == "200x200"

    # 3. create_promotional_poster
    poster_res = await design_mcp_server.create_promotional_poster(
        campaign_id="mcp_test_001",
        business_name="Gupta Electronics",
        locality="Sector 18",
        city="Noida",
        contact_number="9988776655",
        festival="Diwali",
        discount_value="40% OFF",
        offer_description="Home Appliances Mega Sale",
        applicable_products="LED TVs"
    )
    assert poster_res["status"] == "success"
    assert "assets" in poster_res


@pytest.mark.asyncio
async def test_whatsapp_mcp_tools():
    # Test send_whatsapp_message fallback behavior when unconfigured
    res = await whatsapp_mcp_server.send_whatsapp_message(
        recipient_phone="919876543210",
        message_text="Happy Diwali from Sharma Sweets!"
    )
    assert res["status"] in ("sent", "connection_required")
    assert "share_url" in res
    assert "api.whatsapp.com/send" in res["share_url"]

    # Test account status tool
    status = await whatsapp_mcp_server.get_whatsapp_account_status()
    assert "configured" in status
    assert "alternative" in status


@pytest.mark.asyncio
async def test_google_business_mcp_tools():
    locations = await google_business_mcp_server.get_google_business_locations()
    assert "status" in locations

    post = await google_business_mcp_server.create_google_business_post(
        headline="Diwali Sweet Bonanza",
        description="Visit Sharma Sweets for pure desi ghee sweets this Diwali!",
        call_to_action="CALL"
    )
    assert post["status"] in ("created", "connection_required")


@pytest.mark.asyncio
async def test_meta_mcp_tools():
    # Organic Instagram post
    ig = await meta_mcp_server.publish_instagram_post(
        image_url="/static/posters/demo.png",
        caption="Happy Diwali #sweets"
    )
    assert ig["status"] in ("published", "connection_required")

    # Paid Meta Ad Draft - verify strict PAUSED guardrail
    ad_draft = await meta_mcp_server.create_meta_ad_draft(
        headline="Celebrate Diwali with Pure Sweets",
        primary_text="Get 20% off on all sweets in Dhanbad.",
        image_url="/static/posters/demo.png",
        target_locality="Dhanbad",
        target_radius_km=5.0,
        daily_budget_inr=500.0,
        duration_days=7
    )
    assert ad_draft["status"] == "PAUSED"
    assert ad_draft["budget"]["total_budget_inr"] == 3500.0
    assert "guardrail" in ad_draft


# ==============================================================================
# 5. End-to-End REST API Workflow Tests
# ==============================================================================

def test_full_campaign_api_lifecycle():
    # 1. Create Business
    biz_resp = client.post("/api/businesses", json={
        "name": "Sharma Sweets E2E",
        "category": "Sweet Shop",
        "description": "Authentic Indian sweets and snacks",
        "address": "Bank More, Main Road",
        "locality": "Bank More",
        "city": "Dhanbad",
        "contact_number": "9876543210",
        "preferred_language": "English and Hindi",
        "primary_color": "#D97706",
        "secondary_color": "#78350F"
    })
    assert biz_resp.status_code == 201
    business = biz_resp.json()
    biz_id = business["id"]
    assert business["name"] == "Sharma Sweets E2E"

    # 2. Create Campaign in DRAFT
    camp_resp = client.post("/api/campaigns", json={
        "business_id": biz_id,
        "name": "Diwali Dhamaka E2E",
        "festival": "Diwali",
        "target_locality": "Bank More",
        "target_radius_km": 5.0,
        "discount_value": "20% OFF",
        "offer_description": "Flat 20% discount on sweet hampers",
        "applicable_products": "Kaju Katli, Motichoor",
        "poster_style": "Premium festive",
        "terms_and_conditions": "Valid till stocks last"
    })
    assert camp_resp.status_code == 201
    campaign = camp_resp.json()
    camp_id = campaign["id"]
    assert campaign["status"] == "DRAFT"

    # 3. Generate Content
    gen_content_resp = client.post(f"/api/campaigns/{camp_id}/generate-content")
    assert gen_content_resp.status_code == 200
    content_data = gen_content_resp.json()
    assert "whatsapp" in content_data["content"]
    assert "google_business" in content_data["content"]

    # 4. Generate Multi-Size Poster
    gen_poster_resp = client.post(f"/api/campaigns/{camp_id}/generate-poster")
    assert gen_poster_resp.status_code == 200
    poster_data = gen_poster_resp.json()
    assert "story_url" in poster_data["assets"]
    assert "feed_url" in poster_data["assets"]
    assert "google_url" in poster_data["assets"]

    # 5. Regenerate Poster with different template style
    regen_poster_resp = client.post(
        f"/api/campaigns/{camp_id}/regenerate-poster?template_style=modern_minimal"
    )
    assert regen_poster_resp.status_code == 200
    regen_data = regen_poster_resp.json()
    assert "story_url" in regen_data["assets"]

    # 6. Campaign Preview
    preview_resp = client.get(f"/api/campaigns/{camp_id}/preview")
    assert preview_resp.status_code == 200
    preview = preview_resp.json()
    assert preview["campaign"]["id"] == camp_id
    assert preview["content"] is not None
    assert preview["creative"] is not None

    # 7. Approve Campaign
    approve_resp = client.post(f"/api/campaigns/{camp_id}/approve", json={
        "notes": "Approved for Diwali festive dispatch"
    })
    assert approve_resp.status_code == 200
    approved_camp = approve_resp.json()
    assert approved_camp["status"] == "APPROVED"

    # 8. Publish Campaign
    publish_resp = client.post(f"/api/campaigns/{camp_id}/publish", json={
        "platforms": ["whatsapp", "google_business", "meta_instagram", "meta_facebook"]
    })
    assert publish_resp.status_code == 200
    pub_result = publish_resp.json()
    assert pub_result["status"] in ("PUBLISHING", "PUBLISHED")
    assert len(pub_result["results"]) == 4

    # 9. Check Publishing Status & History
    status_resp = client.get(f"/api/campaigns/{camp_id}/publishing-status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert "jobs" in status_data
    assert "logs" in status_data
    assert len(status_data["jobs"]) > 0
