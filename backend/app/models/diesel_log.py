from sqlalchemy import Column, Integer, String, Numeric, Date, Boolean, ForeignKey

from app.db.base import Base


class DieselLog(Base):
    __tablename__ = "diesel_log"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    type = Column(String, nullable=False)  # "purchase" | "issue"
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    issuer = Column(String, nullable=True)
    receiver = Column(String, nullable=True)
    litres = Column(Numeric, nullable=False)
    rate = Column(Numeric, nullable=True)
    amount = Column(Numeric, nullable=True)
    synced = Column(Boolean, default=False)
