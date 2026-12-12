"""Receives pushes from the site server's outbox job (app/sync/outbox.py).

Auth here is NOT a user JWT — the site server isn't a logged-in person, it's
a trusted machine. It authenticates with a shared secret (CLOUD_SYNC_API_KEY)
sent as a header, checked by _require_sync_key below.

Upsert key: each table pushes its own natural key (ticket_number for tickets).
Expense has no natural business key, so it upserts on the site's own `id` —
that's only safe because this cloud copy never takes writes from anywhere
else (READ_ONLY mode blocks every other route), so id collisions can't happen.
"""
import datetime as dt

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from fastapi import Depends

from app.core.config import settings
from app.db.session import get_db
from app.models.expense import Expense
from app.models.weighbridge_ticket import WeighbridgeTicket

router = APIRouter()


def _require_sync_key(x_sync_key: str = Header(default="")):
    if not settings.CLOUD_SYNC_API_KEY or x_sync_key != settings.CLOUD_SYNC_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid sync key")


class TicketPush(BaseModel):
    ticket_number: str
    vehicle_id: int
    material_id: int
    entity_id: int
    shift_id: int | None = None
    direction: str
    counterparty_name: str | None = None
    empty_weight: float
    loaded_weight: float
    empty_weight_time: dt.datetime | None = None
    load_weight_time: dt.datetime | None = None
    rate: float | None = None
    amount: float | None = None
    payment_status: str | None = None
    created_by: int
    created_at: dt.datetime


class ExpensePush(BaseModel):
    id: int
    date: dt.date
    category_id: int
    entity_id: int
    amount: float
    remarks: str | None = None
    created_by: int
    created_at: dt.datetime


class IngestBody(BaseModel):
    tickets: list[TicketPush] = []
    expenses: list[ExpensePush] = []


@router.post("/ingest", dependencies=[Depends(_require_sync_key)])
def ingest(body: IngestBody, db: Session = Depends(get_db)):
    tickets_in = tickets_upd = expenses_in = expenses_upd = 0

    for t in body.tickets:
        row = db.query(WeighbridgeTicket).filter(WeighbridgeTicket.ticket_number == t.ticket_number).first()
        data = t.model_dump()
        if row:
            for k, v in data.items():
                setattr(row, k, v)
            row.synced = True
            tickets_upd += 1
        else:
            db.add(WeighbridgeTicket(**data, synced=True))
            tickets_in += 1

    for e in body.expenses:
        row = db.get(Expense, e.id)
        data = e.model_dump()
        if row:
            for k, v in data.items():
                if k != "id":
                    setattr(row, k, v)
            row.synced = True
            expenses_upd += 1
        else:
            db.add(Expense(**data, synced=True))
            expenses_in += 1

    db.commit()
    return {
        "tickets": {"inserted": tickets_in, "updated": tickets_upd},
        "expenses": {"inserted": expenses_in, "updated": expenses_upd},
    }
