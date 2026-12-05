from sqlalchemy import Column, Integer, String

from app.db.base import Base


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True)
    vehicle_number = Column(String, unique=True, nullable=False)
    vehicle_type = Column(String, nullable=False)  # loader, hitachi, truck, etc.
    notes = Column(String, nullable=True)
