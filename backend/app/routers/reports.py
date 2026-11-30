from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from collections import defaultdict
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Product, StockMovement, CustomerDemand

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])
IST = timezone(timedelta(hours=5, minutes=30))

def _utc_bounds(start_date: date, end_date_exclusive: date):
    start_local = datetime.combine(start_date, time.min, tzinfo=IST)
    end_local = datetime.combine(end_date_exclusive, time.min, tzinfo=IST)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)

def _movement_summary(db: Session, start_utc: datetime, end_utc: datetime):
    rows = (db.query(StockMovement, Product.name)
            .join(Product, Product.id == StockMovement.product_id)
            .filter(StockMovement.created_at >= start_utc, StockMovement.created_at < end_utc).all())
    totals = {"stock_in": 0.0, "stock_out": 0.0}
    grouped = defaultdict(lambda: {"stock_in": 0.0, "stock_out": 0.0, "unit": ""})
    for movement, name in rows:
        qty = float(movement.quantity)
        totals[movement.movement_type] = totals.get(movement.movement_type, 0.0) + qty
        grouped[name][movement.movement_type] += qty
        grouped[name]["unit"] = movement.unit
    return {"movement_count": len(rows), "totals": {k: round(v, 3) for k, v in totals.items()},
            "by_product": [{"product_name": n, **{k: round(v, 3) if isinstance(v, float) else v for k, v in d.items()}}
                           for n, d in sorted(grouped.items())]}

def _demand_summary(db: Session, start_utc: datetime, end_utc: datetime):
    rows = db.query(CustomerDemand).filter(CustomerDemand.created_at >= start_utc,
        CustomerDemand.created_at < end_utc, CustomerDemand.reversed.is_(False)).all()
    grouped = defaultdict(lambda: {"requested_quantity": 0.0, "request_count": 0, "unit": ""})
    for row in rows:
        grouped[row.product_name]["requested_quantity"] += float(row.quantity)
        grouped[row.product_name]["request_count"] += 1
        grouped[row.product_name]["unit"] = row.unit
    return {"request_count": len(rows), "requested_products": [
        {"product_name": n, "requested_quantity": round(d["requested_quantity"], 3),
         "request_count": d["request_count"], "unit": d["unit"]} for n, d in sorted(grouped.items())]}

def _build_report(db: Session, start: date, end: date, label: str):
    start_utc, end_utc = _utc_bounds(start, end + timedelta(days=1))
    return {"period": label, "timezone": "Asia/Kolkata",
        "stock_movements": _movement_summary(db, start_utc, end_utc),
        "unmet_customer_demand": _demand_summary(db, start_utc, end_utc),
        "gross_profit": {"available": False,
            "reason": "Sales revenue is not recorded in the current stock-only workflow."}}

@router.get("/daily")
def daily_report(report_date: date = Query(default_factory=date.today), db: Session = Depends(get_db)):
    return _build_report(db, report_date, report_date, report_date.isoformat())

@router.get("/monthly")
def monthly_report(year: int = Query(ge=2000, le=2100), month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    start = date(year, month, 1)
    next_month = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return _build_report(db, start, next_month - timedelta(days=1), f"{year:04d}-{month:02d}")

@router.get("/inventory-valuation")
def inventory_valuation(db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.active.is_(True)).order_by(Product.name).all()
    total = Decimal("0")
    unpriced, items = [], []
    for p in products:
        value = None
        if p.purchase_cost is None:
            unpriced.append(p.name)
        else:
            value = Decimal(str(p.current_stock)) * Decimal(str(p.purchase_cost))
            total += value
        items.append({"product_id": p.id, "product_name": p.name, "current_stock": float(p.current_stock),
            "unit": p.unit, "purchase_cost_per_unit": float(p.purchase_cost) if p.purchase_cost is not None else None,
            "stock_value": round(float(value), 2) if value is not None else None})
    return {"currency": "INR", "valuation_method": "current_stock multiplied by recorded purchase_cost",
        "total_value_of_priced_stock": round(float(total), 2), "unpriced_products": unpriced, "items": items,
        "note": "Estimated inventory valuation, not revenue or profit."}
