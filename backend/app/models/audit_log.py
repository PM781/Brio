from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, func

from app.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True)
    table_name = Column(String, nullable=False)
    record_id = Column(Integer, nullable=False)
    action = Column(String, nullable=False)  # "insert" | "update" | "delete"
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    changed_at = Column(DateTime(timezone=True), server_default=func.now())
    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
