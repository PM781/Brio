from sqlalchemy import Column, Integer, String, Numeric, Date, Boolean, DateTime, ForeignKey, func

from app.db.base import Base


class LabourPayment(Base):
    __tablename__ = "labour_payments"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    labour_type = Column(String, nullable=False)  # "crusher" | "plant" | "driller" | "office"
    pay_type = Column(String, nullable=False)  # "monthly" | "weekly"
    worker_name = Column(String, nullable=True)
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)  # who was paid, when picked from the staff list
    amount = Column(Numeric, nullable=False)  # wages paid
    advance_amount = Column(Numeric, nullable=True)  # advance given
    payment_mode = Column(String, nullable=True)  # "cash" | "phonepe"
    remarks = Column(String, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    synced = Column(Boolean, default=False)
