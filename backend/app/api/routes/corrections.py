"""Admin-only corrections: edit or delete saved records. Every change is written to the audit log
(who, when, the old values, the new values and the reason), so nothing disappears silently."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.diesel_log import DieselLog
from app.models.entity import Entity
from app.models.expense import Expense, ExpenseCategory
from app.models.fuel_reading import FuelReading
from app.models.labour_payment import LabourPayment
from app.models.ledger import LedgerTransaction
from app.models.material import Material
from app.models.murugan import (
    MuruganExplosivesOrder, MuruganFuelIssue, MuruganLabourPayment, MuruganPayment, MuruganService,
)
from app.models.production import ProductionEntry, StockAdjustment
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.weighbridge_ticket import WeighbridgeTicket
from app.schemas.expense import ExpenseCreate
from app.schemas.ticket import TicketCreate

router = APIRouter()

KINDS = {
    "tickets": WeighbridgeTicket,
    "expenses": Expense,
    "production": ProductionEntry,
    "stock": StockAdjustment,
    "diesel": DieselLog,
    "fuel": FuelReading,
    "payments": LedgerTransaction,
    "labour": LabourPayment,
    "murugan-explosives": MuruganExplosivesOrder,
    "murugan-fuel": MuruganFuelIssue,
    "murugan-payments": MuruganPayment,
    "murugan-services": MuruganService,
    "murugan-labour": MuruganLabourPayment,
}


class Reason(BaseModel):
    reason: str


class TicketEdit(TicketCreate):
    reason: str


class ExpenseEdit(ExpenseCreate):
    reason: str


def _snapshot(row) -> dict:
    return jsonable_encoder({c.key: getattr(row, c.key) for c in inspect(row).mapper.column_attrs})


def _reason(text: str) -> str:
    text = (text or "").strip()
    if len(text) < 3:
        raise HTTPException(status_code=422, detail="Please give a short reason for the change")
    return text


def _get(db: Session, kind: str, record_id: int):
    model = KINDS.get(kind)
    if not model:
        raise HTTPException(status_code=404, detail="Unknown record type")
    row = db.get(model, record_id)
    if not row or (kind == "payments" and row.type != "credit"):
        raise HTTPException(status_code=404, detail="Record not found")
    return row


@router.delete("/{kind}/{record_id}")
def delete_record(kind: str, record_id: int, body: Reason, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    reason = _reason(body.reason)
    row = _get(db, kind, record_id)
    old = _snapshot(row)
    table = row.__tablename__
    db.delete(row)
    db.add(AuditLog(table_name=table, record_id=record_id, action="delete", changed_by=user.id,
                    old_value=old, new_value={"reason": reason}))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This record is referenced by other data and cannot be deleted")
    return {"deleted": record_id}


@router.put("/tickets/{record_id}")
def edit_ticket(record_id: int, body: TicketEdit, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    reason = _reason(body.reason)
    t = _get(db, "tickets", record_id)
    if body.loaded_weight < body.empty_weight:
        raise HTTPException(status_code=422, detail="Loaded weight cannot be less than empty weight")
    for model, fid, label in ((Vehicle, body.vehicle_id, "vehicle"), (Material, body.material_id, "material"), (Entity, body.entity_id, "entity")):
        if not db.get(model, fid):
            raise HTTPException(status_code=422, detail=f"Unknown {label}")
    clash = db.query(WeighbridgeTicket).filter(WeighbridgeTicket.ticket_number == body.ticket_number, WeighbridgeTicket.id != record_id).first()
    if clash:
        raise HTTPException(status_code=409, detail="Ticket number already exists")
    old = _snapshot(t)
    data = body.model_dump(exclude={"reason"})
    if data.get("load_weight_time") is None:
        data["load_weight_time"] = t.load_weight_time  # never blank out the time the reports rely on
    for k, v in data.items():
        setattr(t, k, v)
    t.synced = False
    db.flush()
    db.add(AuditLog(table_name="weighbridge_tickets", record_id=t.id, action="update", changed_by=user.id,
                    old_value=old, new_value={**body.model_dump(mode="json", exclude={"reason"}), "reason": reason}))
    db.commit()
    return {"updated": record_id}


@router.put("/expenses/{record_id}")
def edit_expense(record_id: int, body: ExpenseEdit, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    reason = _reason(body.reason)
    e = _get(db, "expenses", record_id)
    if body.amount <= 0:
        raise HTTPException(status_code=422, detail="Amount must be greater than zero")
    if not db.get(ExpenseCategory, body.category_id):
        raise HTTPException(status_code=422, detail="Unknown category")
    if not db.get(Entity, body.entity_id):
        raise HTTPException(status_code=422, detail="Unknown entity")
    old = _snapshot(e)
    for k, v in body.model_dump(exclude={"reason"}).items():
        setattr(e, k, v)
    e.synced = False
    db.add(AuditLog(table_name="expenses", record_id=e.id, action="update", changed_by=user.id,
                    old_value=old, new_value={**body.model_dump(mode="json", exclude={"reason"}), "reason": reason}))
    db.commit()
    return {"updated": record_id}


@router.get("/audit")
def audit_trail(limit: int = 100, table: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    q = db.query(AuditLog, User.name).join(User, User.id == AuditLog.changed_by)
    q = q.filter(AuditLog.action.in_(["update", "delete"]))
    if table:
        q = q.filter(AuditLog.table_name == table)
    rows = q.order_by(AuditLog.id.desc()).limit(max(1, min(limit, 500))).all()
    return [
        {"id": a.id, "when": a.changed_at, "who": name, "table": a.table_name, "record_id": a.record_id, "action": a.action,
         "reason": (a.new_value or {}).get("reason"), "old": a.old_value, "new": a.new_value}
        for a, name in rows
    ]
