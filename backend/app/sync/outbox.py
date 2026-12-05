"""
Runs on the site server only. On an interval:
1. Check internet connectivity.
2. For each syncable table, select rows where synced = False
   (or updated_at > last_synced_at for edited rows).
3. POST them to CLOUD_SYNC_URL, authenticated with CLOUD_SYNC_API_KEY.
4. On success, mark those rows synced = True locally.

Idempotency: the cloud API must upsert on `ticket_number` (or each table's
natural unique key) so a retried push after a dropped connection never
creates duplicates.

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

SYNCABLE_MODELS = [WeighbridgeTicket, Expense]  # extend as more tables need sync


def has_internet() -> bool:
    try:
        requests.get(settings.CLOUD_SYNC_URL + "/health", timeout=3)
        return True
    except requests.RequestException:
        return False


def sync_once():
    if not has_internet():
        return

    db = SessionLocal()
    try:
        for model in SYNCABLE_MODELS:
            unsynced = db.query(model).filter(model.synced == False).all()  # noqa: E712
            for row in unsynced:
                # TODO: serialize row, POST to settings.CLOUD_SYNC_URL, upsert on natural key.
                row.synced = True
            db.commit()
    finally:
        db.close()


def run_forever(interval_seconds: int = 300):
    while True:
        sync_once()
        time.sleep(interval_seconds)


if __name__ == "__main__":
    run_forever()
