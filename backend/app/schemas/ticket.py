from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class TicketCreate(BaseModel):
    ticket_number: str = Field(min_length=1)
    vehicle_id: int
    material_id: int
    entity_id: int
    shift_id: Optional[int] = None
    direction: Literal["inbound", "outbound"]
    counterparty_name: Optional[str] = None
    empty_weight: Decimal = Field(ge=0)
    loaded_weight: Decimal = Field(ge=0)
    empty_weight_time: Optional[datetime] = None
    load_weight_time: Optional[datetime] = None
    rate: Optional[Decimal] = Field(default=None, ge=0)
    amount: Optional[Decimal] = Field(default=None, ge=0)
    payment_status: Optional[Literal["paid", "credit", "outstanding"]] = None


class TicketOut(TicketCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    net_weight: Optional[Decimal] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    synced: bool
