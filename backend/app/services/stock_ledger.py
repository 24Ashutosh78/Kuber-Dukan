from decimal import Decimal
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..models import Product, StockTransaction, StockMovement, CustomerDemand

def confirm_transaction(db: Session, idempotency_key: str, items):
    existing = db.query(StockTransaction).filter_by(idempotency_key=idempotency_key).first()
    if existing:
        return existing, True

    transaction = StockTransaction(idempotency_key=idempotency_key, status="confirmed")
    db.add(transaction)
    try:
        db.flush()

        for item in items:
            action = item.action
            quantity = Decimal(str(item.quantity))
            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero.")

            if action == "unmet_demand":
                product = db.query(Product).filter_by(id=item.product_id, active=True).first() if item.product_id else None
                product_name = product.name if product else (item.product_name or "Unmatched product")
                db.add(CustomerDemand(
                    transaction_id=transaction.id,
                    product_id=product.id if product else None,
                    product_name=product_name,
                    quantity=quantity,
                    unit=item.unit,
                ))
                continue

            if not item.product_id:
                raise ValueError("A valid product_id is required for stock_in and stock_out.")

            product = db.query(Product).filter_by(id=item.product_id, active=True).with_for_update().first()
            if not product:
                raise ValueError(f"Product {item.product_id} was not found or is inactive.")

            if item.unit != product.unit:
                raise ValueError(
                    f"Unit mismatch for {product.name}: catalogue unit is '{product.unit}', "
                    f"but request unit is '{item.unit}'. Convert or correct it before confirming."
                )

            if action == "stock_out":
                if Decimal(str(product.current_stock)) < quantity:
                    raise ValueError(
                        f"Insufficient stock for {product.name}. Available: {product.current_stock} {product.unit}."
                    )
                product.current_stock = Decimal(str(product.current_stock)) - quantity
            else:
                product.current_stock = Decimal(str(product.current_stock)) + quantity

            db.add(StockMovement(
                transaction_id=transaction.id,
                product_id=product.id,
                movement_type=action,
                quantity=quantity,
                unit=product.unit,
            ))

        db.commit()
        db.refresh(transaction)
        return transaction, False
    except Exception:
        db.rollback()
        raise

def undo_transaction(db: Session, transaction_id: int, idempotency_key: str):
    original = db.query(StockTransaction).filter_by(id=transaction_id).first()
    if not original:
        raise ValueError("Transaction not found.")
    if original.reversal_of_id is not None:
        raise ValueError("A reversal transaction cannot itself be undone.")
    prior_reversal = db.query(StockTransaction).filter_by(reversal_of_id=original.id).first()
    if prior_reversal:
        return prior_reversal, True

    reversal = StockTransaction(
        idempotency_key=idempotency_key,
        status="reversal",
        reversal_of_id=original.id,
    )
    db.add(reversal)
    try:
        db.flush()
        movements = db.query(StockMovement).filter_by(transaction_id=original.id).all()
        for movement in movements:
            product = db.query(Product).filter_by(id=movement.product_id).with_for_update().first()
            if not product:
                raise ValueError(f"Product {movement.product_id} no longer exists.")
            quantity = Decimal(str(movement.quantity))
            if movement.movement_type == "stock_out":
                product.current_stock = Decimal(str(product.current_stock)) + quantity
                reverse_type = "stock_in"
            else:
                if Decimal(str(product.current_stock)) < quantity:
                    raise ValueError(
                        f"Cannot undo stock-in for {product.name}: current stock is below the reversal quantity."
                    )
                product.current_stock = Decimal(str(product.current_stock)) - quantity
                reverse_type = "stock_out"
            db.add(StockMovement(
                transaction_id=reversal.id,
                product_id=product.id,
                movement_type=reverse_type,
                quantity=quantity,
                unit=movement.unit,
            ))

        demands = db.query(CustomerDemand).filter_by(transaction_id=original.id, reversed=False).all()
        for demand in demands:
            demand.reversed = True

        db.commit()
        db.refresh(reversal)
        return reversal, False
    except Exception:
        db.rollback()
        raise
