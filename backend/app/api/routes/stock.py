from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.timeutil import IST
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.material import Material
from app.models.production import ProductionEntry, StockAdjustment
from app.models.user import User
from app.models.weighbridge_ticket import WeighbridgeTicket
from app.schemas.production import AdjustmentCreate, AdjustmentOut

router = APIRouter()


@router.get("/")
def stock_position(
    on: Optional[date] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Stock of every material at the end of day `on` (default today), in tonnes.

    finished: opening/corrections - wastage + received + produced - dispatched
    raw:      opening/corrections - wastage + received - crushed (production entries for boulders)
    """
    on = on or datetime.now(IST).date()
    end_dt = datetime.combine(on + timedelta(days=1), time.min, tzinfo=IST)
    ts = func.coalesce(WeighbridgeTicket.load_weight_time, WeighbridgeTicket.created_at)

    moved = {}
    for material_id, direction, kg in (
        db.query(WeighbridgeTicket.material_id, WeighbridgeTicket.direction, func.sum(WeighbridgeTicket.net_weight))
        .filter(ts < end_dt)
        .group_by(WeighbridgeTicket.material_id, WeighbridgeTicket.direction)
        .all()
    ):
        moved[(material_id, direction)] = float(kg or 0) / 1000  # tickets are in kg

    made = {
        mid: float(t or 0)
        for mid, t in db.query(ProductionEntry.material_id, func.sum(ProductionEntry.tonnes))
        .filter(ProductionEntry.date <= on)
        .group_by(ProductionEntry.material_id)
        .all()
    }
    adjusted = {}
    for mid, kind, t in (
        db.query(StockAdjustment.material_id, StockAdjustment.kind, func.sum(StockAdjustment.tonnes))
        .filter(StockAdjustment.date <= on)
        .group_by(StockAdjustment.material_id, StockAdjustment.kind)
        .all()
    ):
        adjusted[(mid, kind)] = float(t or 0)

    rows = []
    for m in db.query(Material).order_by(Material.category.desc(), Material.name).all():
        base = adjusted.get((m.id, "opening"), 0.0) + adjusted.get((m.id, "correction"), 0.0)
        wastage = abs(adjusted.get((m.id, "wastage"), 0.0))  # stored negative; shown as a positive loss
        received = moved.get((m.id, "inbound"), 0.0)
        dispatched = moved.get((m.id, "outbound"), 0.0)
        made_t = made.get(m.id, 0.0)
        produced = made_t if m.category != "raw" else 0.0
        crushed = made_t if m.category == "raw" else 0.0
        stock = base - wastage + received + produced - dispatched - crushed
        rows.append({
            "material": m.name, "category": m.category,
            "opening_and_corrections": round(base, 3), "received": round(received, 3),
            "produced": round(produced, 3), "crushed": round(crushed, 3),
            "dispatched": round(dispatched, 3), "wastage": round(wastage, 3), "stock": round(stock, 3),
        })
    return {"as_of": on.isoformat(), "materials": rows}


@router.get("/adjustments", response_model=list[AdjustmentOut])
def list_adjustments(limit: int = 50, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = (
        db.query(StockAdjustment, Material.name)
        .join(Material, Material.id == StockAdjustment.material_id)
        .order_by(StockAdjustment.date.desc(), StockAdjustment.id.desc())
        .limit(max(1, min(limit, 500)))
        .all()
    )
    return [
        {"id": a.id, "date": a.date, "material": name, "kind": a.kind, "tonnes": a.tonnes, "remarks": a.remarks}
        for a, name in rows
    ]


@router.post("/adjustments", response_model=AdjustmentOut, status_code=201)
def create_adjustment(
    body: AdjustmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    material = db.get(Material, body.material_id)
    if not material:
        raise HTTPException(status_code=422, detail="Unknown material_id")
    if body.tonnes == 0:
        raise HTTPException(status_code=422, detail="Tonnes cannot be zero")
    if body.kind in ("opening", "wastage") and body.tonnes < 0:
        raise HTTPException(status_code=422, detail=f"Enter {body.kind} as a positive number of tonnes")
    signed = -abs(body.tonnes) if body.kind == "wastage" else body.tonnes

    adj = StockAdjustment(
        date=body.date, material_id=body.material_id, kind=body.kind, tonnes=signed,
        remarks=body.remarks, created_by=user.id, synced=False,
    )
    db.add(adj)
    db.flush()
    db.add(
        AuditLog(
            table_name="stock_adjustments", record_id=adj.id, action="insert", changed_by=user.id,
            new_value={**body.model_dump(mode="json"), "tonnes_signed": str(signed)},
        )
    )
    db.commit()
    db.refresh(adj)
    return {"id": adj.id, "date": adj.date, "material": material.name, "kind": adj.kind,
            "tonnes": adj.tonnes, "remarks": adj.remarks}
