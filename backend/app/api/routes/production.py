from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.shift_utils import get_or_create_shift
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.material import Material
from app.models.production import ProductionEntry
from app.models.shift import Shift
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.production import ProductionCreate, ProductionOut

router = APIRouter()


def _out(entry, material, shift_label, machine):
    return {
        "id": entry.id, "date": entry.date, "shift": shift_label, "material": material,
        "machine": machine, "tonnes": entry.tonnes, "remarks": entry.remarks,
    }


@router.get("/", response_model=list[ProductionOut])
def list_production(
    on: Optional[date] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = (
        db.query(ProductionEntry, Material.name, Shift.label, Vehicle.vehicle_number)
        .join(Material, Material.id == ProductionEntry.material_id)
        .outerjoin(Shift, Shift.id == ProductionEntry.shift_id)
        .outerjoin(Vehicle, Vehicle.id == ProductionEntry.machine_id)
    )
    if on:
        q = q.filter(ProductionEntry.date == on)
    rows = q.order_by(ProductionEntry.date.desc(), ProductionEntry.id.desc()).limit(max(1, min(limit, 500))).all()
    return [_out(e, m, s, v) for e, m, s, v in rows]


@router.post("/", response_model=ProductionOut, status_code=201)
def create_production(
    body: ProductionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if body.tonnes <= 0:
        raise HTTPException(status_code=422, detail="Tonnes must be greater than zero")
    material = db.get(Material, body.material_id)
    if not material:
        raise HTTPException(status_code=422, detail="Unknown material_id")
    machine = db.get(Vehicle, body.machine_id) if body.machine_id else None
    if body.machine_id and not machine:
        raise HTTPException(status_code=422, detail="Unknown machine_id")

    shift = get_or_create_shift(db, body.date, body.shift_label)
    entry = ProductionEntry(
        date=body.date, shift_id=shift.id, material_id=body.material_id, machine_id=body.machine_id,
        tonnes=body.tonnes, remarks=body.remarks, created_by=user.id, synced=False,
    )
    db.add(entry)
    db.flush()
    db.add(
        AuditLog(
            table_name="production_entries", record_id=entry.id, action="insert",
            changed_by=user.id, new_value=body.model_dump(mode="json"),
        )
    )
    db.commit()
    db.refresh(entry)
    return _out(entry, material.name, shift.label, machine.vehicle_number if machine else None)
