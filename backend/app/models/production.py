from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, func

from app.db.base import Base


class ProductionEntry(Base):
    """Tonnes of a material produced in a shift (the MATERIAL sheet). For a raw material such as
    Boulders the entry means tonnes crushed (consumed)."""

    __tablename__ = "production_entries"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    shift_id = Column(Integer, ForeignKey("shifts.id"), nullable=True)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    machine_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)  # vehicles doubles as the machine list
    tonnes = Column(Numeric, nullable=False)
    remarks = Column(String, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    synced = Column(Boolean, default=False)


class StockAdjustment(Base):
    """Opening stock, wastage/loss, and corrections. `tonnes` is signed (wastage is negative)."""

    __tablename__ = "stock_adjustments"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    kind = Column(String, nullable=False)  # "opening" | "wastage" | "correction"
    tonnes = Column(Numeric, nullable=False)
    remarks = Column(String, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    synced = Column(Boolean, default=False)
