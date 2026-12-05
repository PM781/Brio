from sqlalchemy import Column, Integer, String

from app.db.base import Base


class Entity(Base):
    __tablename__ = "entities"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)  # e.g. your own company vs. a murugan's
