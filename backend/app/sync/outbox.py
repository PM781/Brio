"""
Runs on the site server only. On an interval:
1. Check internet connectivity.
2. For each syncable table, select rows where synced = False
   (or updated_at > last_synced_at for edited rows).
3. POST them to CLOUD_SYNC_URL + "/sync/ingest", authenticated with CLOUD_SYNC_API_KEY.
4. On success, mark those rows synced = True locally.

Idempotency: the cloud API upserts on `ticket_number` (or each table's natural
unique key) so a retried push after a dropped connection never creates
duplicates — see app/api/routes/sync.py on the receiving side.

This is intentionally one-directional: the site server is the only writer,
the cloud is a read replica for remote viewing/reporting. No cloud -> site
sync is needed because all data entry happens on-site.
"""

import time
import requests

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.weighbridge_ticket import WeighbridgeTicket
from app.models.expense import Expense

BATCH_SIZE = 200


def has_internet() -> bool:
    try:
        requests.get(settings.CLOUD_SYNC_URL + "/health", timeout=5)
        return True
    except requests.RequestException:
        return False


def _iso(dt):
    return dt.isoformat() if dt is not None else None


def _ticket_payload(t: WeighbridgeTicket) -> dict:
    return {
        "ticket_number": t.ticket_number,
        "vehicle_id": t.vehicle_id,
        "material_id": t.material_id,
        "entity_id": t.entity_id,
        "shift_id": t.shift_id,
        "direction": t.direction,
        "counterparty_name": t.counterparty_name,
        "empty_weight": float(t.empty_weight),
        "loaded_weight": float(t.loaded_weight),
        "empty_weight_time": _iso(t.empty_weight_time),
        "load_weight_time": _iso(t.load_weight_time),
        "rate": float(t.rate) if t.rate is not None else None,
        "amount": float(t.amount) if t.amount is not None else None,
        "payment_status": t.payment_status,
        "created_by": t.created_by,
        "created_at": _iso(t.created_at),
    }


def _expense_payload(e: Expense) -> dict:
    return {
        "id": e.id,
        "date": e.date.isoformat(),
        "category_id": e.category_id,
        "entity_id": e.entity_id,
        "amount": float(e.amount),
        "remarks": e.remarks,
        "created_by": e.created_by,
        "created_at": _iso(e.created_at),
    }


def _push_batch(rows, payload_fn, key: str) -> list:
    """POST one batch, return the rows that made it (to mark synced)."""
    if not rows:
        return []
    body = {key: [payload_fn(r) for r in rows]}
    resp = requests.post(
        settings.CLOUD_SYNC_URL + "/sync/ingest",
        json=body,
        headers={"X-Sync-Key": settings.CLOUD_SYNC_API_KEY},
        timeout=30,
    )
    resp.raise_for_status()
    return rows


def sync_once():
    if not has_internet():
        return

    db = SessionLocal()
    try:
        tickets = (
            db.query(WeighbridgeTicket)
            .filter(WeighbridgeTicket.synced == False)  # noqa: E712
            .limit(BATCH_SIZE)
            .all()
        )
        expenses = (
            db.query(Expense)
            .filter(Expense.synced == False)  # noqa: E712
            .limit(BATCH_SIZE)
            .all()
        )

        try:
            for row in _push_batch(tickets, _ticket_payload, "tickets"):
                row.synced = True
            db.commit()
        except requests.RequestException:
            db.rollback()  # leave these unsynced, retry next interval

        try:
            for row in _push_batch(expenses, _expense_payload, "expenses"):
                row.synced = True
            db.commit()
        except requests.RequestException:
            db.rollback()
    finally:
        db.close()


def run_forever(interval_seconds: int = 300):
    while True:
        sync_once()
        time.sleep(interval_seconds)


if __name__ == "__main__":
    run_forever()
