import datetime as dt
from typing import Optional

from pydantic import BaseModel, ConfigDict


class _ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class EntityOut(_ORM):
    id: int
    name: str


class MaterialOut(_ORM):
    id: int
    name: str
    category: str


class ExpenseCategoryOut(_ORM):
    id: int
    name: str


class VehicleCreate(BaseModel):
    vehicle_number: str
    vehicle_type: str
    notes: Optional[str] = None


class VehicleOut(VehicleCreate, _ORM):
    id: int


class ShiftGet(BaseModel):
    date: dt.date
    label: str  # "Day" | "Night"


class ShiftOut(_ORM):
    id: int
    date: dt.date
    label: str
