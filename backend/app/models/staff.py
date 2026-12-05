from sqlalchemy import Column, Integer, String, Numeric, Date, Boolean, DateTime, ForeignKey, UniqueConstraint, func

from app.db.base import Base


class Staff(Base):
    """Everyone on the payroll list: accountants and all labour categories."""
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True)
    sl_no = Column(Integer, nullable=True)  # serial number from the paper list
    name = Column(String, nullable=False)
    designation = Column(String, nullable=True)
    group = Column(String, nullable=False, server_default="staff")  # staff | plant | crusher | murugan
    role = Column(String, nullable=False, server_default="labourer")  # login role: accountant | labourer
    phone = Column(String, nullable=True)
    monthly_salary = Column(Numeric, nullable=True)
    active = Column(Boolean, nullable=False, server_default="true")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # set once a login is created
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class StaffAttendance(Base):
    __tablename__ = "staff_attendance"
    __table_args__ = (UniqueConstraint("staff_id", "date", name="uq_attendance_staff_date"),)

    id = Column(Integer, primary_key=True)
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=False)
    date = Column(Date, nullable=False)
    status = Column(String, nullable=False)  # P present | A absent | H half day
    marked_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
