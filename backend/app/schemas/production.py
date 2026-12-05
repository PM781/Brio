import datetime as dt
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel


class ProductionCreate(BaseModel):
    date: dt.date
    shift_label: Literal["Day", "Night"]
    material_id: int
    machine_id: Optional[int] = None
    tonnes: Decimal
    remarks: Optional[str] = None


class ProductionOut(BaseModel):
    id: int
    date: dt.date
    shift: Optional[str] = None
    material: str
    machine: Optional[str] = None
    tonnes: Decimal
    remarks: Optional[str] = None


class AdjustmentCreate(BaseModel):
    date: dt.date
    material_id: int
    kind: Literal["opening", "wastage", "correction"]
    tonnes: Decimal  # opening/wastage: enter a positive amount; correction: + or -
    remarks: Optional[str] = None


class AdjustmentOut(BaseModel):
    id: int
    date: dt.date
    material: str
    kind: str
    tonnes: Decimal  # signed: wastage shows as negative
    remarks: Optional[str] = None
