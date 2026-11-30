import json
import urllib.parse
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import List, Optional
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Invoice, Product, StockTransaction

router = APIRouter(prefix="/api/v1/invoices", tags=["Billing & Invoices"])
IST = timezone(timedelta(hours=5, minutes=30))

DEFAULT_RETAIL_PRICES = {
    "sugar": 44.0,
    "chini": 44.0,
    "cheeni": 44.0,
    "rin soap": 15.0,
    "rin": 15.0,
    "bikaneri bhujia": 30.0,
    "bikaneri": 30.0,
    "haldiram bhujia": 35.0,
    "haldiram": 35.0,
    "rice": 52.0,
    "chawal": 52.0,
    "dal": 110.0,
}

class InvoiceItemInput(BaseModel):
    product_id: Optional[int] = None
    product_name: str
    quantity: float = Field(gt=0)
    unit: str
    unit_price: Optional[float] = Field(default=None, ge=0)

class GenerateInvoiceRequest(BaseModel):
    transaction_id: Optional[int] = None
    customer_name: Optional[str] = "Walk-in Customer"
    customer_phone: Optional[str] = ""
    shop_name: Optional[str] = "Apna Kirana Store"
    shop_address: Optional[str] = "Near Main Market, Delhi NCR"
    items: List[InvoiceItemInput] = Field(min_length=1)
    discount_amount: float = Field(default=0.0, ge=0)
    payment_mode: str = Field(default="Cash", description="Cash, UPI, or Khata / Due")
    notes: Optional[str] = "Thank you for shopping with us!"

class InvoiceItemOutput(BaseModel):
    product_id: Optional[int]
    product_name: str
    quantity: float
    unit: str
    unit_price: float
    line_total: float

class InvoiceOutput(BaseModel):
    invoice_number: str
    transaction_id: Optional[int]
    created_at_formatted: str
    shop_name: str
    shop_address: str
    customer_name: str
    customer_phone: str
    items: List[InvoiceItemOutput]
    subtotal: float
    discount_amount: float
    grand_total: float
    payment_mode: str
    notes: str
    voice_announcement: str
    whatsapp_share_url: str

def _get_default_rate(product: Optional[Product], name: str) -> float:
    key = name.strip().lower()
    if key in DEFAULT_RETAIL_PRICES:
        return DEFAULT_RETAIL_PRICES[key]
    for k, v in DEFAULT_RETAIL_PRICES.items():
        if k in key:
            return v
    if product and product.purchase_cost:
        # Standard 20% retail markup over purchase cost
        return round(float(product.purchase_cost) * 1.20, 2)
    return 20.0

@router.post("/generate", response_model=InvoiceOutput)
def generate_invoice(payload: GenerateInvoiceRequest, db: Session = Depends(get_db)):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Cannot generate an empty invoice.")

    # 1. Resolve rates & compute line totals
    resolved_items: List[InvoiceItemOutput] = []
    subtotal = 0.0

    for item in payload.items:
        prod = db.query(Product).filter_by(id=item.product_id).first() if item.product_id else None
        rate = item.unit_price if (item.unit_price is not None and item.unit_price > 0) else _get_default_rate(prod, item.product_name)
        qty = round(float(item.quantity), 3)
        line_total = round(qty * rate, 2)
        subtotal += line_total

        resolved_items.append(InvoiceItemOutput(
            product_id=prod.id if prod else item.product_id,
            product_name=prod.name if prod else item.product_name,
            quantity=qty,
            unit=item.unit,
            unit_price=round(rate, 2),
            line_total=line_total,
        ))

    subtotal = round(subtotal, 2)
    discount = round(min(payload.discount_amount, subtotal), 2)
    grand_total = round(max(0.0, subtotal - discount), 2)

    now_ist = datetime.now(IST)
    now_str = now_ist.strftime("%d-%b-%Y %I:%M %p")
    invoice_num = f"INV-{now_ist.strftime('%Y%m%d')}-{uuid4().hex[:4].upper()}"

    # 2. Persist to database
    items_dump = [item.model_dump() for item in resolved_items]
    invoice_row = Invoice(
        invoice_number=invoice_num,
        transaction_id=payload.transaction_id,
        customer_name=payload.customer_name or "Walk-in Customer",
        customer_phone=payload.customer_phone or "",
        subtotal=Decimal(str(subtotal)),
        discount_amount=Decimal(str(discount)),
        grand_total=Decimal(str(grand_total)),
        payment_mode=payload.payment_mode,
        items_json=json.dumps(items_dump),
    )
    db.add(invoice_row)
    db.commit()

    # 3. Formatted WhatsApp Receipt Text
    wa_text = (
        f"🧾 *CASH MEMO / INVOICE*\n"
        f"*{payload.shop_name}*\n"
        f"📍 {payload.shop_address}\n"
        f"--------------------------------\n"
        f"Bill No: *{invoice_num}*\n"
        f"Date: {now_str}\n"
        f"Customer: {payload.customer_name or 'Walk-in Customer'}\n"
        f"--------------------------------\n"
        f"*ITEMS:*\n"
    )
    for idx, it in enumerate(resolved_items, 1):
        wa_text += f"{idx}. {it.product_name} ({it.quantity} {it.unit} @ ₹{it.unit_price}) = *₹{it.line_total}*\n"

    wa_text += (
        f"--------------------------------\n"
        f"Subtotal: ₹{subtotal:.2f}\n"
    )
    if discount > 0:
        wa_text += f"Special Discount: -₹{discount:.2f}\n"

    wa_text += (
        f"*GRAND TOTAL: ₹{grand_total:.2f}*\n"
        f"Payment Mode: *{payload.payment_mode}*\n"
        f"--------------------------------\n"
        f"_{payload.notes}_\n"
        f"Visit again! 🙏"
    )

    encoded_wa = urllib.parse.quote(wa_text)
    phone_param = f"phone={payload.customer_phone}&" if payload.customer_phone and payload.customer_phone.strip() else ""
    whatsapp_url = f"https://api.whatsapp.com/send?{phone_param}text={encoded_wa}"

    # 4. Spoken Audio Announcement
    if discount > 0:
        voice_text = f"Bill amount {int(subtotal)} rupaye bana. {int(discount)} rupaye discount ke baad final total {int(grand_total)} rupaye hua."
    else:
        voice_text = f"Bill amount total {int(grand_total)} rupaye hua. Payment mode {payload.payment_mode}."

    return InvoiceOutput(
        invoice_number=invoice_num,
        transaction_id=payload.transaction_id,
        created_at_formatted=now_str,
        shop_name=payload.shop_name or "Apna Kirana Store",
        shop_address=payload.shop_address or "Main Market",
        customer_name=payload.customer_name or "Walk-in Customer",
        customer_phone=payload.customer_phone or "",
        items=resolved_items,
        subtotal=subtotal,
        discount_amount=discount,
        grand_total=grand_total,
        payment_mode=payload.payment_mode,
        notes=payload.notes or "Thank you for shopping with us!",
        voice_announcement=voice_text,
        whatsapp_share_url=whatsapp_url,
    )

@router.get("/recent")
def list_recent_invoices(db: Session = Depends(get_db)):
    rows = db.query(Invoice).order_by(Invoice.id.desc()).limit(20).all()
    results = []
    for r in rows:
        results.append({
            "id": r.id,
            "invoice_number": r.invoice_number,
            "transaction_id": r.transaction_id,
            "customer_name": r.customer_name,
            "customer_phone": r.customer_phone,
            "subtotal": float(r.subtotal),
            "discount_amount": float(r.discount_amount),
            "grand_total": float(r.grand_total),
            "payment_mode": r.payment_mode,
            "created_at": r.created_at.isoformat() if r.created_at else "",
            "items": json.loads(r.items_json) if r.items_json else []
        })
    return {"total_count": len(results), "invoices": results}
