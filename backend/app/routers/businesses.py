import os
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Business, ConnectedAccount
from ..schemas import BusinessCreate, BusinessUpdate, BusinessOut, ConnectedAccountOut

router = APIRouter(prefix="/api/businesses", tags=["Businesses Onboarding"])

LOGO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "static", "logos"))
os.makedirs(LOGO_DIR, exist_ok=True)

@router.post("", response_model=BusinessOut, status_code=201)
def create_business(payload: BusinessCreate, db: Session = Depends(get_db)):
    """Create a new business profile with branding preferences."""
    business = Business(
        name=payload.name.strip(),
        category=payload.category.strip(),
        description=payload.description.strip() if payload.description else None,
        logo_url=payload.logo_url,
        address=payload.address.strip(),
        city=payload.city.strip(),
        locality=payload.locality.strip(),
        contact_number=payload.contact_number.strip(),
        website=payload.website.strip() if payload.website else None,
        preferred_language=payload.preferred_language,
        brand_colors=payload.brand_colors,
        brand_fonts=payload.brand_fonts,
    )
    db.add(business)
    db.commit()
    db.refresh(business)

    # Initialize standard mock connected accounts
    default_platforms = ["whatsapp", "google_business", "meta_instagram", "meta_facebook"]
    for p in default_platforms:
        acc = ConnectedAccount(
            business_id=business.id,
            platform=p,
            account_id=f"{p}-{business.id}",
            account_name=f"{business.name} ({p.title()})",
            status="unconnected"
        )
        db.add(acc)
    db.commit()

    return business

@router.get("", response_model=List[BusinessOut])
def list_businesses(db: Session = Depends(get_db)):
    """List all registered businesses."""
    return db.query(Business).order_by(Business.id.desc()).all()

@router.get("/{business_id}", response_model=BusinessOut)
def get_business(business_id: int, db: Session = Depends(get_db)):
    """Fetch business profile by ID."""
    business = db.query(Business).filter(Business.id == business_id).first()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found.")
    return business

@router.patch("/{business_id}", response_model=BusinessOut)
def update_business(business_id: int, payload: BusinessUpdate, db: Session = Depends(get_db)):
    """Update business profile details."""
    business = db.query(Business).filter(Business.id == business_id).first()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found.")

    updates = payload.model_dump(exclude_unset=True)
    for field, val in updates.items():
        if val is not None and isinstance(val, str):
            val = val.strip()
        setattr(business, field, val)

    db.commit()
    db.refresh(business)
    return business

@router.post("/{business_id}/logo")
async def upload_business_logo(
    business_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and attach official business logo without distortion."""
    business = db.query(Business).filter(Business.id == business_id).first()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found.")

    filename = f"business_{business_id}_{file.filename}"
    file_path = os.path.join(LOGO_DIR, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    business.logo_url = f"/static/logos/{filename}"
    db.commit()
    return {"status": "success", "logo_url": business.logo_url}

@router.get("/{business_id}/connected-accounts", response_model=List[ConnectedAccountOut])
def list_connected_accounts(business_id: int, db: Session = Depends(get_db)):
    """List connected platform integrations for this business."""
    return db.query(ConnectedAccount).filter(ConnectedAccount.business_id == business_id).all()
