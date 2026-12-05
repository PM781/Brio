"""Outstanding payments (credit sales).

Balance for a party = opening balance + credit/outstanding outbound tickets - payments received.
Nothing is double-entered: the billed figure is derived from tickets, and ledger_transactions
holds only the payments received ("credit" rows). No new tables, so no migration is needed.
"""
import datetime as dt
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.ledger import LedgerAccount, LedgerTransaction
from app.models.user import User
from app.models.weighbridge_ticket import WeighbridgeTicket as Ticket

router = APIRouter()


def _key(name: str) -> str:
    return " ".join((name or "").split()).lower()


def _clean(name: str) -> str:
    return " ".join((name or "").split())


class PaymentCreate(BaseModel):
    party_name: str
    date: dt.date
    amount: Decimal
    payment_mode: Literal["cash", "phonepe", "rtgs", "cheque"] = "cash"


class OpeningSet(BaseModel):
    party_name: str
    amount: Decimal


def _find_account(db: Session, name: str):
    k = _key(name)
    for a in db.query(LedgerAccount).filter(LedgerAccount.party_type == "client").all():
        if _key(a.party_name) == k:
            return a
    return None


@router.get("/")
def outstanding(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    parties = {}

    def slot(name):
        return parties.setdefault(_key(name), {
            "party": _clean(name), "opening": 0.0, "billed": 0.0, "paid": 0.0, "last_payment": None, "credit_tickets": 0})

    for a in db.query(LedgerAccount).filter(LedgerAccount.party_type == "client").all():
        slot(a.party_name)["opening"] = float(a.opening_balance or 0)

    tickets = (
        db.query(Ticket.counterparty_name, Ticket.amount)
        .filter(Ticket.direction == "outbound", Ticket.payment_status.in_(["credit", "outstanding"]))
        .all()
    )
    for name, amount in tickets:
        if not _clean(name):
            continue
        s = slot(name)
        s["billed"] += float(amount or 0)
        s["credit_tickets"] += 1

    accounts = {a.id: a for a in db.query(LedgerAccount).filter(LedgerAccount.party_type == "client").all()}
    for t in db.query(LedgerTransaction).filter(LedgerTransaction.type == "credit").all():
        a = accounts.get(t.account_id)
        if not a:
            continue
        s = slot(a.party_name)
        s["paid"] += float(t.amount or 0)
        if not s["last_payment"] or t.date.isoformat() > s["last_payment"]:
            s["last_payment"] = t.date.isoformat()

    rows = []
    for s in parties.values():
        s["balance"] = round(s["opening"] + s["billed"] - s["paid"], 2)
        rows.append(s)
    rows.sort(key=lambda r: r["balance"], reverse=True)
    return {"total_outstanding": round(sum(r["balance"] for r in rows), 2), "parties": rows}


@router.get("/payments")
def list_payments(limit: int = 50, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = (
        db.query(LedgerTransaction, LedgerAccount.party_name)
        .join(LedgerAccount, LedgerAccount.id == LedgerTransaction.account_id)
        .filter(LedgerTransaction.type == "credit")
        .order_by(LedgerTransaction.date.desc(), LedgerTransaction.id.desc())
        .limit(max(1, min(limit, 500)))
        .all()
    )
    return [{"id": t.id, "date": t.date, "party": p, "amount": t.amount, "payment_mode": t.payment_mode} for t, p in rows]


@router.post("/payments", status_code=201)
def add_payment(body: PaymentCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    name = _clean(body.party_name)
    if not name:
        raise HTTPException(status_code=422, detail="Party name is required")
    if body.amount <= 0:
        raise HTTPException(status_code=422, detail="Amount must be greater than zero")
    acct = _find_account(db, name)
    if not acct:
        acct = LedgerAccount(party_name=name, party_type="client", opening_balance=0)
        db.add(acct)
        db.flush()
    txn = LedgerTransaction(
        account_id=acct.id, date=body.date, type="credit", amount=body.amount,
        payment_mode=body.payment_mode, is_outstanding=False, synced=False,
    )
    db.add(txn)
    db.flush()
    db.add(AuditLog(table_name="ledger_transactions", record_id=txn.id, action="insert",
                    changed_by=user.id, new_value=body.model_dump(mode="json")))
    db.commit()
    return {"id": txn.id, "party": acct.party_name, "amount": txn.amount}


@router.post("/opening", status_code=201)
def set_opening(body: OpeningSet, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Amount a party already owed before Brio started. Setting it again replaces the old figure."""
    name = _clean(body.party_name)
    if not name:
        raise HTTPException(status_code=422, detail="Party name is required")
    if body.amount < 0:
        raise HTTPException(status_code=422, detail="Opening balance cannot be negative")
    acct = _find_account(db, name)
    old = float(acct.opening_balance or 0) if acct else None
    if not acct:
        acct = LedgerAccount(party_name=name, party_type="client", opening_balance=body.amount)
        db.add(acct)
        db.flush()
    else:
        acct.opening_balance = body.amount
    db.add(AuditLog(table_name="ledger_accounts", record_id=acct.id, action="update" if old is not None else "insert",
                    changed_by=user.id, old_value={"opening_balance": old}, new_value={"opening_balance": float(body.amount)}))
    db.commit()
    return {"party": acct.party_name, "opening": acct.opening_balance}
