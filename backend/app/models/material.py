from sqlalchemy import Column, Integer, String

from app.db.base import Base


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)  # Boulders, 20mm, M-Sand, etc.
    category = Column(String, nullable=False)  # "raw" | "finished"
