"""Labour payments: wages and advances for crusher, plant, driller labour, and office/monthly staff."""
import datetime as dt
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.labour_payment import LabourPayment
from app.models.staff import Staff
from app.models.user import User

router = APIRouter()


class LabourCreate(BaseModel):
    date: dt.date
    labour_type: Literal["crusher", "plant", "driller", "office"]
    pay_type: Literal["monthly", "weekly"]
    worker_name: Optional[str] = None
    staff_id: Optional[int] = None
    amount: Decimal = Decimal(0)
    advance_amount: Decimal = Decimal(0)
    payment_mode: Literal["cash", "phonepe"] = "cash"
    remarks: Optional[str] = None


def _f(x):
    return float(x or 0)


@router.get("/")
def list_labour(start: Optional[dt.date] = None, end: Optional[dt.date] = None, limit: int = 100,
                db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    today = dt.date.today()
    start = start or today.replace(day=1)
    end = end or today
    rows = (
        db.query(LabourPayment)
        .filter(LabourPayment.date >= start, LabourPayment.date <= end)
        .order_by(LabourPayment.date.desc(), LabourPayment.id.desc())
        .all()
    )
    summary = {}
    for r in rows:
        s = summary.setdefault((r.labour_type, r.pay_type), {"labour_type": r.labour_type, "pay_type": r.pay_type, "wages": 0.0, "advances": 0.0, "entries": 0})
        s["wages"] += _f(r.amount)
        s["advances"] += _f(r.advance_amount)
        s["entries"] += 1
    wages = sum(_f(r.amount) for r in rows)
    adv = sum(_f(r.advance_amount) for r in rows)
    return {
        "start": start, "end": end,
        "totals": {"wages": round(wages, 2), "advances": round(adv, 2), "total": round(wages + adv, 2), "entries": len(rows)},
        "summary": sorted(summary.values(), key=lambda s: (s["labour_type"], s["pay_type"])),
        "recent": [
            {"id": r.id, "date": r.date, "labour_type": r.labour_type, "pay_type": r.pay_type, "worker_name": r.worker_name,
             "amount": r.amount, "advance_amount": r.advance_amount, "payment_mode": r.payment_mode, "remarks": r.remarks}
            for r in rows[: max(1, min(limit, 500))]
        ],
    }


@router.post("/", status_code=201)
def add_labour(body: LabourCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.amount < 0 or body.advance_amount < 0:
        raise HTTPException(status_code=422, detail="Amounts cannot be negative")
    if body.amount + body.advance_amount <= 0:
        raise HTTPException(status_code=422, detail="Enter a wage amount, an advance, or both")
    worker = (body.worker_name or "").strip() or None
    if body.staff_id:
        person = db.get(Staff, body.staff_id)
        if not person:
            raise HTTPException(status_code=422, detail="Unknown staff member")
        worker = person.name
    row = LabourPayment(
        date=body.date, labour_type=body.labour_type, pay_type=body.pay_type, staff_id=body.staff_id,
        worker_name=worker, amount=body.amount,
        advance_amount=body.advance_amount, payment_mode=body.payment_mode,
        remarks=(body.remarks or "").strip() or None, created_by=user.id, synced=False,
    )
    db.add(row)
    db.flush()
    db.add(AuditLog(table_name="labour_payments", record_id=row.id, action="insert", changed_by=user.id,
                    new_value=body.model_dump(mode="json")))
    db.commit()
    return {"id": row.id}
