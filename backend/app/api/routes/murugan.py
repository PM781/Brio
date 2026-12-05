"""The murugan's account: boulders they supply, what we supply back, services, payments and the monthly statement.

Statement for a month (positive = we owe the murugan):
    closing = opening + boulders (tonnes x rate) + services - supplies (diesel + explosives) - payments
Boulder tonnage comes from weighbridge tickets (inbound, party name matches settings.MURUGAN_PARTY_MATCH).
"""
import calendar
import datetime as dt
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.timeutil import IST
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.murugan import (
    MuruganExplosivesOrder, MuruganFuelIssue, MuruganLabourPayment, MuruganOpening,
    MuruganPayment, MuruganRate, MuruganService,
)
from app.models.user import User
from app.models.weighbridge_ticket import WeighbridgeTicket

router = APIRouter()

RATE_ITEMS = [
    ("boulders", "Boulders (per tonne)"),
    ("diesel", "Diesel (per litre)"),
    ("gel", "Gel / thota box (each)"),
    ("connector", "Booster / connector (each)"),
    ("nonel_3mtr", "Nonel 3 mtr (each)"),
    ("nonel_4mtr", "Nonel 4 mtr (each)"),
    ("no_ed", "No ED (each)"),
    ("solar_ed", "Solar ED (each)"),
]
EXPLOSIVE_FIELDS = [("thota_box", "gel"), ("booster", "connector"), ("nonel_3mtr", "nonel_3mtr"),
                    ("nonel_4mtr", "nonel_4mtr"), ("no_ed", "no_ed"), ("solar_ed", "solar_ed")]


def _f(x):
    return float(x or 0)


def _month(m: str):
    try:
        y, mo = (int(x) for x in m.split("-"))
        first = dt.date(y, mo, 1)
    except Exception:
        raise HTTPException(status_code=422, detail="month must look like 2026-08")
    return first, dt.date(y, mo, calendar.monthrange(y, mo)[1])


def _next_month(d: dt.date) -> dt.date:
    return dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def _rate(db: Session, item: str, month_first: dt.date):
    r = (db.query(MuruganRate).filter(MuruganRate.item == item, MuruganRate.effective_from <= month_first)
         .order_by(MuruganRate.effective_from.desc(), MuruganRate.id.desc()).first())
    return _f(r.rate) if r else None


def _month_figures(db: Session, first: dt.date):
    last = dt.date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
    start_dt = dt.datetime.combine(first, dt.time.min, tzinfo=IST)
    end_dt = dt.datetime.combine(_next_month(first), dt.time.min, tzinfo=IST)
    ts = func.coalesce(WeighbridgeTicket.load_weight_time, WeighbridgeTicket.created_at)
    kg, n = (
        db.query(func.coalesce(func.sum(WeighbridgeTicket.net_weight), 0), func.count(WeighbridgeTicket.id))
        .filter(WeighbridgeTicket.direction == "inbound",
                WeighbridgeTicket.counterparty_name.ilike(f"%{settings.MURUGAN_PARTY_MATCH}%"),
                ts >= start_dt, ts < end_dt)
        .one()
    )
    tonnes = _f(kg) / 1000
    missing, rates = [], {}
    for item, _ in RATE_ITEMS:
        rates[item] = _rate(db, item, first)

    boulder_rate = rates["boulders"]
    if boulder_rate is None:
        missing.append("boulders")
    boulders_amt = tonnes * (boulder_rate or 0)

    litres = _f(db.query(func.coalesce(func.sum(MuruganFuelIssue.litres), 0))
                .filter(MuruganFuelIssue.date >= first, MuruganFuelIssue.date <= last).scalar())
    supplies = []
    diesel_rate = rates["diesel"]
    if litres and diesel_rate is None:
        missing.append("diesel")
    supplies.append({"item": "Diesel", "quantity": litres, "rate": diesel_rate or 0, "amount": litres * (diesel_rate or 0)})
    for field, rate_item in EXPLOSIVE_FIELDS:
        qty = _f(db.query(func.coalesce(func.sum(getattr(MuruganExplosivesOrder, field)), 0))
                 .filter(MuruganExplosivesOrder.date >= first, MuruganExplosivesOrder.date <= last).scalar())
        rt = rates[rate_item]
        if qty and rt is None:
            missing.append(rate_item)
        label = dict(RATE_ITEMS)[rate_item].split(" (")[0]
        supplies.append({"item": label, "quantity": qty, "rate": rt or 0, "amount": qty * (rt or 0)})
    supplies_total = sum(s["amount"] for s in supplies)

    services = {}
    for sv in db.query(MuruganService).filter(MuruganService.date >= first, MuruganService.date <= last).all():
        s = services.setdefault(sv.kind, {"kind": sv.kind, "quantity": 0.0, "amount": 0.0})
        s["quantity"] += _f(sv.quantity)
        s["amount"] += _f(sv.amount)
    services_total = sum(s["amount"] for s in services.values())

    pays = db.query(MuruganPayment).filter(MuruganPayment.date >= first, MuruganPayment.date <= last,
                                              MuruganPayment.kind == "payment").all()
    cash, phonepe, paid = (sum(_f(getattr(p, c)) for p in pays) for c in ("cash_amount", "phonepe_amount", "total_amount"))

    movement = boulders_amt + services_total - supplies_total - paid
    return {
        "tickets": n, "tonnes": round(tonnes, 3), "boulder_rate": boulder_rate or 0, "boulders_amount": round(boulders_amt, 2),
        "supplies": [{**s, "quantity": round(s["quantity"], 2), "amount": round(s["amount"], 2)} for s in supplies],
        "supplies_total": round(supplies_total, 2),
        "services": [{**s, "quantity": round(s["quantity"], 2), "amount": round(s["amount"], 2)} for s in services.values()],
        "services_total": round(services_total, 2),
        "payments": {"cash": round(cash, 2), "phonepe": round(phonepe, 2), "total": round(paid, 2)},
        "movement": round(movement, 2), "missing_rates": sorted(set(missing)),
    }


@router.get("/statement")
def statement(month: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    first, _last = _month(month)
    op = db.query(MuruganOpening).order_by(MuruganOpening.month_start.desc(), MuruganOpening.id.desc()).first()
    note, opening = None, 0.0
    if not op:
        note = "No opening balance has been entered, so this statement starts from zero."
    elif first < op.month_start:
        note = f"This month is before the opening balance month ({op.month_start:%b %Y}); showing a zero opening."
    else:
        opening = _f(op.amount)
        m = op.month_start
        while m < first:  # roll the balance forward month by month
            opening += _month_figures(db, m)["movement"]
            m = _next_month(m)
    fig = _month_figures(db, first)
    return {"month": month, "opening": round(opening, 2), **fig, "closing": round(opening + fig["movement"], 2), "note": note}


# ---------------- rates & opening ----------------
class RateSet(BaseModel):
    item: str
    effective_from: dt.date
    rate: Decimal


@router.get("/rates")
def get_rates(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(MuruganRate).order_by(MuruganRate.effective_from.desc(), MuruganRate.id.desc()).all()
    op = db.query(MuruganOpening).order_by(MuruganOpening.month_start.desc(), MuruganOpening.id.desc()).first()
    return {
        "items": [{"key": k, "label": l} for k, l in RATE_ITEMS],
        "rates": [{"id": r.id, "item": r.item, "effective_from": r.effective_from, "rate": r.rate} for r in rows],
        "opening": {"month_start": op.month_start, "amount": op.amount} if op else None,
    }


@router.post("/rates", status_code=201)
def set_rate(body: RateSet, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.item not in dict(RATE_ITEMS):
        raise HTTPException(status_code=422, detail="Unknown rate item")
    if body.rate < 0:
        raise HTTPException(status_code=422, detail="Rate cannot be negative")
    r = MuruganRate(item=body.item, effective_from=body.effective_from.replace(day=1), rate=body.rate)
    db.add(r)
    db.flush()
    db.add(AuditLog(table_name="murugan_rates", record_id=r.id, action="insert", changed_by=user.id, new_value=body.model_dump(mode="json")))
    db.commit()
    return {"id": r.id}


class OpeningSet(BaseModel):
    month: str
    amount: Decimal


@router.post("/opening", status_code=201)
def set_opening(body: OpeningSet, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    first, _l = _month(body.month)
    o = MuruganOpening(month_start=first, amount=body.amount)
    db.add(o)
    db.flush()
    db.add(AuditLog(table_name="murugan_opening", record_id=o.id, action="insert", changed_by=user.id,
                    new_value={"month_start": first.isoformat(), "amount": float(body.amount)}))
    db.commit()
    return {"id": o.id}


# ---------------- dated entries ----------------
class ExplosivesIn(BaseModel):
    date: dt.date
    thota_box: int = 0
    booster: int = 0
    nonel_3mtr: int = 0
    nonel_4mtr: int = 0
    no_ed: int = 0
    solar_ed: int = 0


class FuelIn(BaseModel):
    date: dt.date
    issuer: Optional[str] = None
    receiver: Optional[str] = None
    litres: Decimal
    rate: Optional[Decimal] = None


class PaymentIn(BaseModel):
    date: dt.date
    cash_amount: Decimal = Decimal(0)
    phonepe_amount: Decimal = Decimal(0)
    kind: Literal["payment", "gst"] = "payment"
    remarks: Optional[str] = None


class ServiceIn(BaseModel):
    date: dt.date
    kind: Literal["machine_hours", "shifting", "drilling", "other"]
    quantity: Decimal
    rate: Decimal
    remarks: Optional[str] = None


class LabourIn(BaseModel):
    date: dt.date
    cash_amount: Decimal = Decimal(0)
    phonepe_amount: Decimal = Decimal(0)


def _ser(model, row):
    return {c.key: getattr(row, c.key) for c in model.__mapper__.column_attrs}


KINDS = {
    "explosives": (MuruganExplosivesOrder, ExplosivesIn),
    "fuel": (MuruganFuelIssue, FuelIn),
    "payments": (MuruganPayment, PaymentIn),
    "services": (MuruganService, ServiceIn),
    "labour": (MuruganLabourPayment, LabourIn),
}


@router.get("/entries/{kind}")
def list_entries(kind: str, month: Optional[str] = None, limit: int = 200, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if kind not in KINDS:
        raise HTTPException(status_code=404, detail="Unknown entry type")
    model = KINDS[kind][0]
    q = db.query(model)
    if month:
        first, last = _month(month)
        q = q.filter(model.date >= first, model.date <= last)
    rows = q.order_by(model.date.desc(), model.id.desc()).limit(max(1, min(limit, 1000))).all()
    return [_ser(model, r) for r in rows]


@router.post("/entries/{kind}", status_code=201)
def add_entry(kind: str, body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if kind not in KINDS:
        raise HTTPException(status_code=404, detail="Unknown entry type")
    model, schema = KINDS[kind]
    try:
        data = schema(**body)
    except Exception as e:
        raise HTTPException(status_code=422, detail="Please check the values entered") from e
    vals = data.model_dump()
    if kind == "fuel":
        if data.litres <= 0:
            raise HTTPException(status_code=422, detail="Litres must be greater than zero")
        vals["amount"] = data.litres * data.rate if data.rate is not None else None
    elif kind == "explosives":
        if any(v < 0 for k, v in vals.items() if k != "date") or not any(v for k, v in vals.items() if k != "date"):
            raise HTTPException(status_code=422, detail="Enter at least one quantity (no negatives)")
    elif kind in ("payments", "labour"):
        if data.cash_amount < 0 or data.phonepe_amount < 0 or data.cash_amount + data.phonepe_amount <= 0:
            raise HTTPException(status_code=422, detail="Enter a cash and/or PhonePe amount")
        vals["total_amount"] = data.cash_amount + data.phonepe_amount
    elif kind == "services":
        if data.quantity <= 0 or data.rate < 0:
            raise HTTPException(status_code=422, detail="Quantity must be above zero and rate cannot be negative")
        vals["amount"] = data.quantity * data.rate
    row = model(**vals)
    db.add(row)
    db.flush()
    db.add(AuditLog(table_name=model.__tablename__, record_id=row.id, action="insert", changed_by=user.id,
                    new_value={k: (str(v) if not isinstance(v, (int, float, str, type(None))) else v) for k, v in vals.items()}))
    db.commit()
    return {"id": row.id}
