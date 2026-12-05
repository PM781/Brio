from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    Boolean,
    ForeignKey,
    func,
    Computed,
)

from app.db.base import Base


class WeighbridgeTicket(Base):
    __tablename__ = "weighbridge_tickets"

    id = Column(Integer, primary_key=True)
    ticket_number = Column(String, unique=True, nullable=False)  # idempotency key for sync

    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    shift_id = Column(Integer, ForeignKey("shifts.id"), nullable=True)

    direction = Column(String, nullable=False)  # "inbound" | "outbound"
    counterparty_name = Column(String, nullable=True)  # supplier if inbound, client if outbound

    empty_weight = Column(Numeric, nullable=False)
    loaded_weight = Column(Numeric, nullable=False)
    net_weight = Column(Numeric, Computed("loaded_weight - empty_weight"))

    empty_weight_time = Column(DateTime(timezone=True), nullable=True)
    load_weight_time = Column(DateTime(timezone=True), nullable=True)

    rate = Column(Numeric, nullable=True)
    amount = Column(Numeric, nullable=True)
    payment_status = Column(String, nullable=True)  # "paid" | "credit" | "outstanding"

    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    synced = Column(Boolean, default=False)
