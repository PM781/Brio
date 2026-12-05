from sqlalchemy import Column, Integer, String, Date, DateTime

from app.db.base import Base


class Shift(Base):
    __tablename__ = "shifts"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    label = Column(String, nullable=False)  # "Day" / "Night"
    start_time = Column(DateTime(timezone=True), nullable=True)  # timing is flexible
    end_time = Column(DateTime(timezone=True), nullable=True)
