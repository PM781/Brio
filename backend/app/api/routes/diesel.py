"""Diesel tank stock and per-machine fuel readings. Uses the existing diesel_log and fuel_readings tables."""
import datetime as dt
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.diesel_log import DieselLog
from app.models.fuel_reading import FuelReading
from app.models.user import User
from app.models.vehicle import Vehicle

router = APIRouter()


class DieselCreate(BaseModel):
    date: dt.date
    type: Literal["opening", "purchase", "issue"]
    litres: Decimal
    vehicle_id: Optional[int] = None
    rate: Optional[Decimal] = None
    issuer: Optional[str] = None
    receiver: Optional[str] = None


class FuelCreate(BaseModel):
    date: dt.date
    vehicle_id: int
    litres: Decimal
    start_hr: Decimal
    end_hr: Decimal


def _f(x):
    return float(x or 0)


@router.get("/")
def diesel_summary(limit: int = 50, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(DieselLog).all()
    opening = sum(_f(r.litres) for r in rows if r.type == "opening")
    bought = sum(_f(r.litres) for r in rows if r.type == "purchase")
    issued = sum(_f(r.litres) for r in rows if r.type == "issue")
    spend = sum(_f(r.amount) for r in rows if r.type == "purchase")

    names = {v.id: v.vehicle_number for v in db.query(Vehicle).all()}
    by_vehicle = {}
    for r in rows:
        if r.type == "issue":
            n = names.get(r.vehicle_id, "Unassigned")
            by_vehicle[n] = by_vehicle.get(n, 0) + _f(r.litres)

    recent = sorted(rows, key=lambda r: (r.date, r.id), reverse=True)[: max(1, min(limit, 500))]
    return {
        "tank_litres": round(opening + bought - issued, 2),
        "opening": round(opening, 2), "purchased": round(bought, 2), "issued": round(issued, 2),
        "purchase_spend": round(spend, 2),
        "by_vehicle": sorted(({"vehicle": k, "litres": round(v, 2)} for k, v in by_vehicle.items()), key=lambda x: -x["litres"]),
        "recent": [
            {"id": r.id, "date": r.date, "type": r.type, "vehicle": names.get(r.vehicle_id), "litres": r.litres,
             "rate": r.rate, "amount": r.amount, "issuer": r.issuer, "receiver": r.receiver}
            for r in recent
        ],
    }


@router.post("/", status_code=201)
def add_diesel(body: DieselCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.litres <= 0:
        raise HTTPException(status_code=422, detail="Litres must be greater than zero")
    if body.rate is not None and body.rate < 0:
        raise HTTPException(status_code=422, detail="Rate cannot be negative")
    if body.type == "issue":
        if not body.vehicle_id:
            raise HTTPException(status_code=422, detail="Choose the machine or vehicle that received the diesel")
    if body.vehicle_id and not db.get(Vehicle, body.vehicle_id):
        raise HTTPException(status_code=422, detail="Unknown vehicle_id")
    amount = body.litres * body.rate if (body.type == "purchase" and body.rate is not None) else None
    row = DieselLog(
        date=body.date, type=body.type, vehicle_id=body.vehicle_id if body.type == "issue" else None,
        issuer=body.issuer or None, receiver=body.receiver or None, litres=body.litres,
        rate=body.rate if body.type == "purchase" else None, amount=amount, synced=False,
    )
    db.add(row)
    db.flush()
    db.add(AuditLog(table_name="diesel_log", record_id=row.id, action="insert", changed_by=user.id,
                    new_value=body.model_dump(mode="json")))
    db.commit()
    return {"id": row.id}


@router.get("/readings")
def fuel_readings(limit: int = 50, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = (
        db.query(FuelReading, Vehicle.vehicle_number)
        .join(Vehicle, Vehicle.id == FuelReading.vehicle_id)
        .order_by(FuelReading.date.desc(), FuelReading.id.desc())
        .all()
    )
    out, agg = [], {}
    for r, name in rows:
        hrs = _f(r.end_hr) - _f(r.start_hr)
        lph = round(_f(r.litres) / hrs, 2) if hrs > 0 else None
        out.append({"id": r.id, "date": r.date, "machine": name, "litres": r.litres, "start_hr": r.start_hr,
                    "end_hr": r.end_hr, "total_hr": round(hrs, 2), "litres_per_hr": lph})
        a = agg.setdefault(name, {"machine": name, "litres": 0.0, "hours": 0.0, "readings": 0})
        a["litres"] += _f(r.litres)
        a["hours"] += hrs
        a["readings"] += 1
    summary = [
        {"machine": a["machine"], "readings": a["readings"], "litres": round(a["litres"], 2), "hours": round(a["hours"], 2),
         "litres_per_hr": round(a["litres"] / a["hours"], 2) if a["hours"] > 0 else None}
        for a in agg.values()
    ]
    summary.sort(key=lambda s: s["machine"])
    return {"summary": summary, "recent": out[: max(1, min(limit, 500))]}


@router.post("/readings", status_code=201)
def add_reading(body: FuelCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.litres <= 0:
        raise HTTPException(status_code=422, detail="Litres must be greater than zero")
    if body.end_hr <= body.start_hr:
        raise HTTPException(status_code=422, detail="End hour reading must be greater than the start reading")
    if not db.get(Vehicle, body.vehicle_id):
        raise HTTPException(status_code=422, detail="Unknown machine")
    row = FuelReading(date=body.date, vehicle_id=body.vehicle_id, litres=body.litres,
                      start_hr=body.start_hr, end_hr=body.end_hr)
    db.add(row)
    db.flush()
    db.add(AuditLog(table_name="fuel_readings", record_id=row.id, action="insert", changed_by=user.id,
                    new_value=body.model_dump(mode="json")))
    db.commit()
    return {"id": row.id}
