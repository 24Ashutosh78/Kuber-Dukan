import os
from contextlib import asynccontextmanager
from collections import defaultdict
from decimal import Decimal
from uuid import uuid4
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .routers.reports import router as reports_router
from .routers.marketing import router as marketing_router
from .routers.invoices import router as invoices_router
from .routers.businesses import router as businesses_router
from .routers.campaigns import router as campaigns_router
from sqlalchemy.orm import Session
from sqlalchemy import text
from .database import Base, engine, get_db
from .models import Product, StockTransaction, StockMovement, CustomerDemand
from .schemas import ProductOut, ProductCreate, ProductUpdate, VoiceQuantityRequest, VoiceInterpretRequest, VoiceInterpretResponse, ConfirmTransactionRequest, UndoTransactionRequest
from .seed import seed_products
from .services.quantity_parser import extract_latest_quantity
from .services.voice_interpreter import interpret_transcript
from .services.stock_ledger import confirm_transaction, undo_transaction

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with next(get_db()) as db:
        seed_products(db)
    yield

app = FastAPI(title="Kuber API", description="Voice-first stock and demand management.", version="0.5.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

app.include_router(reports_router)
app.include_router(marketing_router)
app.include_router(invoices_router)
app.include_router(businesses_router)
app.include_router(campaigns_router)

static_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static"))
os.makedirs(static_path, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_path), name="static")
@app.get("/api/v1/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "kuber-api", "database": "connected"}

@app.get("/api/v1/products", response_model=list[ProductOut])
def list_products(db: Session = Depends(get_db)):
    return db.query(Product).filter(Product.active.is_(True)).order_by(Product.name).all()

@app.post("/api/v1/products", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Product name cannot be blank.")

    existing = db.query(Product).filter(Product.name.ilike(name)).first()
    if existing:
        raise HTTPException(status_code=409, detail="A product with this name already exists.")

    product = Product(
        name=name,
        aliases=payload.aliases.strip(),
        unit=payload.unit.strip(),
        current_stock=Decimal("0"),
        minimum_stock=payload.minimum_stock,
        purchase_cost=payload.purchase_cost,
        active=True,
    )
    db.add(product)
    db.flush()

    # Opening stock is recorded as a stock_in ledger movement, not silently
    # written into current_stock. This preserves inventory history.
    if payload.initial_stock > 0:
        transaction = StockTransaction(
            idempotency_key=f"product-opening-{uuid4().hex}",
            status="confirmed",
        )
        db.add(transaction)
        db.flush()
        db.add(StockMovement(
            transaction_id=transaction.id,
            product_id=product.id,
            movement_type="stock_in",
            quantity=payload.initial_stock,
            unit=product.unit,
        ))
        product.current_stock = payload.initial_stock

    db.commit()
    db.refresh(product)
    return product


@app.patch("/api/v1/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    changes = payload.model_dump(exclude_unset=True)
    if "name" in changes:
        changes["name"] = changes["name"].strip()
        if not changes["name"]:
            raise HTTPException(status_code=422, detail="Product name cannot be blank.")
        duplicate = db.query(Product).filter(
            Product.name.ilike(changes["name"]),
            Product.id != product_id,
        ).first()
        if duplicate:
            raise HTTPException(status_code=409, detail="Another product already uses this name.")

    if "aliases" in changes and changes["aliases"] is not None:
        changes["aliases"] = changes["aliases"].strip()
    if "unit" in changes and changes["unit"] is not None:
        changes["unit"] = changes["unit"].strip()
        if not changes["unit"]:
            raise HTTPException(status_code=422, detail="Unit cannot be blank.")

    # Stock is intentionally not editable here. Use stock-in/stock-out
    # transactions so every quantity change remains in the ledger.
    for field, value in changes.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


@app.get("/api/v1/dashboard")
def dashboard(db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.active.is_(True)).all()
    low = [p for p in products if p.current_stock <= p.minimum_stock]
    return {"product_count": len(products), "low_stock_count": len(low),
            "low_stock_products": [{"id": p.id, "name": p.name, "current_stock": float(p.current_stock),
            "minimum_stock": float(p.minimum_stock), "unit": p.unit} for p in low],
            "message": "Kuber demo inventory is ready."}

@app.post("/api/v1/voice/quantity")
def voice_quantity(payload: VoiceQuantityRequest):
    result = extract_latest_quantity(payload.transcript)
    if not result["quantity"]:
        note = "Quantity not recognized. Keep this capture pending for verification."
    elif result["corrected"]:
        q = result["quantity"]
        note = f"Correction detected: use {q['normalized_value']} {q['normalized_unit']}. Verify before saving."
    else:
        q = result["quantity"]
        note = f"Quantity detected: {q['normalized_value']} {q['normalized_unit']}. Verify before saving."
    return {"transcript": payload.transcript, **result, "note": note}

def detect_voice_action(transcript: str) -> str:
    """Infer an action only when the spoken wording gives a clear signal."""
    import re
    text_value = transcript.lower()

    demand_patterns = [
        r"customer", r"customers", r"mang(?:a|i|e|wa)", r"maang", r"demand",
        r"available nahi", r"stock nahi", r"nahi tha", r"nahi hai", r"out of stock",
        r"नहीं था", r"नहीं है", r"मांग", r"माँग",r"नहीं है", r"नहीं मिला", r"नहीं मिली",
        r"खत्म हो गया", r"खत्म है",
        r"उपलब्ध नहीं", r"स्टॉक खत्म",
        r"available nahi", r"nahi mila", r"nahi mili",
    ]
    stock_in_patterns = [
        r"aaya", r"aayi", r"aaye", r"received", r"purchase", r"bought",
        r"delivered", r"stock in", r"jama",
        r"\badd\s+karo\b", r"\badd\s+kar\s+do\b",
        r"\badd\s+karna\b", r"\bdaal\s+do\b", r"\bdaalo\b",
        r"\bstore\s+kar(?:o|na)?\b",
        r"जमा", r"आया", r"आई", r"आयी", r"मिला", r"मिली",
        r"डाल दो", r"डालो", r"जोड़ दो",
        r"ऐड करो", r"ऐड कर दो", r"एड करो", r"एड कर दो",
        r"जोड़ो", r"जोड़ दो", r"डाल दो", r"डालो",
    ]
    stock_out_patterns = [
        r"sold", r"sale", r"bika", r"biki", r"becha", r"diya", r"nikla", r"used",
        r"stock out", r"बेचा", r"बिका", r"बिकी", r"बिक्री"
    ]

    if any(re.search(pattern, text_value) for pattern in demand_patterns):
        return "unmet_demand"
    if any(re.search(pattern, text_value) for pattern in stock_in_patterns):
        return "stock_in"
    if any(re.search(pattern, text_value) for pattern in stock_out_patterns):
        return "stock_out"
    raise ValueError("I couldn't determine the transaction type. Choose Stock out, Stock in, or Customer demand and try again.")


@app.post("/api/v1/voice/interpret", response_model=VoiceInterpretResponse)
def voice_interpret(payload: VoiceInterpretRequest, db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.active.is_(True)).all()
    try:
        selected_action = detect_voice_action(payload.transcript) if payload.action == "auto" else payload.action
        items, ready = interpret_transcript(payload.transcript, products, selected_action)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if not items:
        return {"transcript": payload.transcript, "items": [], "ready_to_confirm": False,
                "note": "No product quantities recognized. Keep this capture pending for verification."}
    return {"transcript": payload.transcript, "items": items, "ready_to_confirm": ready,
            "note": f"Detected transaction type: {selected_action}. Interpretation only: inventory has not been changed. Review each item before confirmation."}

@app.post("/api/v1/transactions/confirm")
def confirm_stock_transaction(payload: ConfirmTransactionRequest, db: Session = Depends(get_db)):
    try:
        transaction, duplicate = confirm_transaction(db, payload.idempotency_key, payload.items)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"transaction_id": transaction.id, "status": transaction.status, "duplicate_request": duplicate,
            "message": "Transaction already processed; no duplicate stock change." if duplicate else "Transaction confirmed and ledger entries saved."}

@app.post("/api/v1/transactions/{transaction_id}/undo")
def undo_stock_transaction(transaction_id: int, payload: UndoTransactionRequest, db: Session = Depends(get_db)):
    try:
        transaction, already_undone = undo_transaction(db, transaction_id, payload.idempotency_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"reversal_transaction_id": transaction.id, "status": transaction.status, "already_undone": already_undone,
            "message": "Transaction was already undone." if already_undone else "Reversal recorded. Original ledger history was preserved."}

@app.get("/api/v1/transactions/{transaction_id}")
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    transaction = db.query(StockTransaction).filter_by(id=transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    movements = db.query(StockMovement).filter_by(transaction_id=transaction_id).all()
    demands = db.query(CustomerDemand).filter_by(transaction_id=transaction_id).all()
    return {"transaction_id": transaction.id, "status": transaction.status, "reversal_of_id": transaction.reversal_of_id,
            "created_at": transaction.created_at,
            "stock_movements": [{"product_id": m.product_id, "product_name": m.product.name,
                "movement_type": m.movement_type, "quantity": float(m.quantity), "unit": m.unit} for m in movements],
            "unmet_demand": [{"product_id": d.product_id, "product_name": d.product_name,
                "quantity": float(d.quantity), "unit": d.unit, "reversed": d.reversed} for d in demands]}

@app.get("/api/v1/demand")
def list_customer_demand(db: Session = Depends(get_db)):
    records = db.query(CustomerDemand).filter(CustomerDemand.reversed.is_(False)).all()
    grouped = defaultdict(lambda: {"product_id": None, "product_name": "", "requested_quantity": 0.0, "unit": "", "request_count": 0})
    for record in records:
        key = (record.product_id, record.product_name, record.unit)
        row = grouped[key]
        row["product_id"] = record.product_id
        row["product_name"] = record.product_name
        row["requested_quantity"] += float(record.quantity)
        row["unit"] = record.unit
        row["request_count"] += 1
    products = sorted(grouped.values(), key=lambda x: (-x["request_count"], x["product_name"].lower()))
    return {"total_requests": len(records), "products": products}

@app.get("/api/v1/restock/recommendations")
def restock_recommendations(db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.active.is_(True)).all()
    demands = db.query(CustomerDemand).filter(CustomerDemand.reversed.is_(False)).all()
    demand_by_product = defaultdict(lambda: {"count": 0, "quantity": 0.0})
    for record in demands:
        if record.product_id is not None:
            demand_by_product[record.product_id]["count"] += 1
            demand_by_product[record.product_id]["quantity"] += float(record.quantity)
    recommendations = []
    for product in products:
        current, minimum = float(product.current_stock), float(product.minimum_stock)
        demand = demand_by_product[product.id]
        low_stock, repeated_demand = current <= minimum, demand["count"] >= 2
        if low_stock or repeated_demand:
            reasons = []
            if low_stock:
                reasons.append("Current stock is at or below the minimum stock threshold.")
            if repeated_demand:
                reasons.append("Customers have requested this product repeatedly.")
            target = minimum * 2 if minimum > 0 else current + demand["quantity"]
            recommendations.append({"product_id": product.id, "product_name": product.name,
                "current_stock": current, "minimum_stock": minimum, "unit": product.unit,
                "unmet_demand_count": demand["count"], "unmet_demand_quantity": round(demand["quantity"], 3),
                "suggested_restock_quantity": round(max(0.0, target - current), 3), "reasons": reasons})
    recommendations.sort(key=lambda x: (-x["unmet_demand_count"], x["current_stock"] - x["minimum_stock"]))
    return {"recommendation_count": len(recommendations), "recommendations": recommendations}
