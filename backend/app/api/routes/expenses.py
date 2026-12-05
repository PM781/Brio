from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.entity import Entity
from app.models.expense import Expense, ExpenseCategory
from app.models.user import User
from app.schemas.expense import ExpenseCreate, ExpenseOut

router = APIRouter()


@router.get("/", response_model=list[ExpenseOut])
def list_expenses(
    limit: int = 50,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    limit = max(1, min(limit, 500))
    return db.query(Expense).order_by(Expense.date.desc(), Expense.id.desc()).limit(limit).all()


@router.post("/", response_model=ExpenseOut, status_code=201)
def create_expense(
    body: ExpenseCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if body.amount <= 0:
        raise HTTPException(status_code=422, detail="Amount must be greater than zero")
    if not db.get(ExpenseCategory, body.category_id):
        raise HTTPException(status_code=422, detail="Unknown category_id")
    if not db.get(Entity, body.entity_id):
        raise HTTPException(status_code=422, detail="Unknown entity_id")

    expense = Expense(**body.model_dump(), created_by=user.id, synced=False)
    db.add(expense)
    db.flush()
    db.add(
        AuditLog(
            table_name="expenses",
            record_id=expense.id,
            action="insert",
            changed_by=user.id,
            new_value=body.model_dump(mode="json"),
        )
    )
    db.commit()
    db.refresh(expense)
    return expense
