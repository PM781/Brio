from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.shift_utils import get_or_create_shift
from app.db.session import get_db
from app.models.entity import Entity
from app.models.expense import ExpenseCategory
from app.models.material import Material
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.lookups import (
    EntityOut,
    ExpenseCategoryOut,
    MaterialOut,
    ShiftGet,
    ShiftOut,
    VehicleCreate,
    VehicleOut,
)

router = APIRouter()


@router.get("/entities", response_model=list[EntityOut])
def entities(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Entity).order_by(Entity.name).all()


@router.get("/materials", response_model=list[MaterialOut])
def materials(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Material).order_by(Material.name).all()


@router.get("/expense-categories", response_model=list[ExpenseCategoryOut])
def expense_categories(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(ExpenseCategory).order_by(ExpenseCategory.name).all()


@router.get("/vehicles", response_model=list[VehicleOut])
def vehicles(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Vehicle).order_by(Vehicle.vehicle_number).all()


@router.post("/vehicles", response_model=VehicleOut, status_code=201)
def create_vehicle(body: VehicleCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    number = body.vehicle_number.strip().upper()
    if db.query(Vehicle).filter(Vehicle.vehicle_number == number).first():
        raise HTTPException(status_code=409, detail="Vehicle already exists")
    vehicle = Vehicle(vehicle_number=number, vehicle_type=body.vehicle_type, notes=body.notes)
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.post("/shifts", response_model=ShiftOut)
def shift_endpoint(body: ShiftGet, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Shift times are flexible, so a shift is just (date, Day/Night); created on first use."""
    label = body.label.strip().capitalize()
    if label not in ("Day", "Night"):
        raise HTTPException(status_code=422, detail="label must be 'Day' or 'Night'")
    shift = get_or_create_shift(db, body.date, label)
    db.commit()
    db.refresh(shift)
    return shift
