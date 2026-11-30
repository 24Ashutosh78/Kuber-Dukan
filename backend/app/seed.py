from sqlalchemy.orm import Session
from .models import Product, Business, ConnectedAccount

# English, Hinglish and Devanagari aliases are stored together.
# Keep aliases comma-separated because the voice interpreter splits on
# commas, semicolons and pipes.
DEMO_PRODUCTS = [
    {
        "name": "Sugar",
        "aliases": "chini,cheeni,sugar,चीनी,शक्कर",
        "unit": "kg",
        "current_stock": 18,
        "minimum_stock": 10,
        "purchase_cost": 38,
    },
    {
        "name": "Rin Soap",
        "aliases": "rin sabun,rin soap,रिन साबुन,रिन",
        "unit": "unit",
        "current_stock": 24,
        "minimum_stock": 8,
        "purchase_cost": 10,
    },
    {
        "name": "Bikaneri Bhujia",
        "aliases": "bikaneri,bikaneri bhujia,बीकानेरी भुजिया",
        "unit": "packet",
        "current_stock": 6,
        "minimum_stock": 10,
        "purchase_cost": 22,
    },
    {
        "name": "Haldiram Bhujia",
        "aliases": "haldiram,haldiram bhujia,हल्दीराम भुजिया",
        "unit": "packet",
        "current_stock": 12,
        "minimum_stock": 8,
        "purchase_cost": 25,
    },
    {
        "name": "Rice",
        "aliases": "chawal,rice,चावल",
        "unit": "kg",
        "current_stock": 32,
        "minimum_stock": 12,
        "purchase_cost": 42,
    },
    {
        "name": "Dal",
        "aliases": "dal,lentils,दाल",
        "unit": "kg",
        "current_stock": 9,
        "minimum_stock": 10,
        "purchase_cost": 85,
    },
]


def seed_products(db: Session):
    """Create demo products, or refresh aliases without resetting live stock."""
    for item in DEMO_PRODUCTS:
        product = db.query(Product).filter(Product.name == item["name"]).first()

        if product is None:
            db.add(Product(**item))
            continue

        # Existing databases already have demo products. Update only aliases;
        # never reset current_stock, minimum_stock or purchase_cost here.
        product.aliases = item["aliases"]

    # Seed initial demo business for Festival Marketing Studio
    if db.query(Business).count() == 0:
        demo_biz = Business(
            name="Sharma Sweets",
            category="Sweet Shop & Snacks",
            description="Authentic Indian sweets, handcrafted desi ghee mithai, and fresh festive snack hampers.",
            address="Shop No. 12, Main Market Road",
            locality="Bank More",
            city="Dhanbad, Jharkhand",
            contact_number="+91 98765 43210",
            website="https://sharmasweets.in",
            preferred_language="English and Hindi",
            brand_colors="#173c40,#d7f36b",
            brand_fonts="Manrope, DM Sans"
        )
        db.add(demo_biz)
        db.flush()

        for p in ["whatsapp", "google_business", "meta_instagram", "meta_facebook"]:
            db.add(ConnectedAccount(
                business_id=demo_biz.id,
                platform=p,
                account_id=f"{p}-demo-1",
                account_name=f"Sharma Sweets ({p.title()})",
                status="unconnected"
            ))

    db.commit()
