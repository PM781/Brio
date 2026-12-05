from sqlalchemy import Column, Integer, Numeric, Date, ForeignKey, Computed

from app.db.base import Base


class FuelReading(Base):
    __tablename__ = "fuel_readings"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    litres = Column(Numeric, nullable=False)
    start_hr = Column(Numeric, nullable=False)
    end_hr = Column(Numeric, nullable=False)
    total_hr = Column(Numeric, Computed("end_hr - start_hr"))
