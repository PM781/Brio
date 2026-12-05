from datetime import date

from sqlalchemy.orm import Session

from app.models.shift import Shift


def get_or_create_shift(db: Session, day: date, label: str) -> Shift:
    """Shift times are flexible, so a shift is just (date, Day/Night); created on first use."""
    shift = db.query(Shift).filter(Shift.date == day, Shift.label == label).first()
    if not shift:
        shift = Shift(date=day, label=label)
        db.add(shift)
        db.flush()
    return shift
