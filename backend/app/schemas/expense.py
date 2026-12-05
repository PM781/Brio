import datetime as dt
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ExpenseCreate(BaseModel):
    date: dt.date
    category_id: int
    entity_id: int
    amount: Decimal
    remarks: Optional[str] = None


class ExpenseOut(ExpenseCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: dt.datetime
    synced: bool
