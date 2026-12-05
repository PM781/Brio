"""Admin-only user management: create logins, change roles, deactivate, reset passwords."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.permissions import ROLES
from app.core.security import hash_password
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.user import User

router = APIRouter()


class UserCreate(BaseModel):
    name: str
    phone: str
    password: str
    role: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    active: Optional[bool] = None
    password: Optional[str] = None


def _row(u: User):
    return {"id": u.id, "name": u.name, "phone": u.phone, "role": u.role, "active": u.active, "created_at": u.created_at}


def _check_password(pw: str):
    if len(pw) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters")


def _admin_count(db: Session) -> int:
    return db.query(User).filter(User.role == "admin", User.active.is_(True)).count()


@router.get("/")
def list_users(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return {"roles": ROLES, "users": [_row(u) for u in db.query(User).order_by(User.id).all()]}


@router.post("/", status_code=201)
def create_user(body: UserCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    name, phone = body.name.strip(), body.phone.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Name is required")
    if not phone.isdigit() or len(phone) < 10:
        raise HTTPException(status_code=422, detail="Phone must be digits only, at least 10 long")
    if body.role not in ROLES:
        raise HTTPException(status_code=422, detail="Unknown role")
    _check_password(body.password)
    if db.query(User).filter(User.phone == phone).first():
        raise HTTPException(status_code=409, detail="That phone number already has a login")
    u = User(name=name, phone=phone, password_hash=hash_password(body.password), role=body.role, active=True)
    db.add(u)
    db.flush()
    db.add(AuditLog(table_name="users", record_id=u.id, action="insert", changed_by=admin.id,
                    new_value={"name": name, "phone": phone, "role": body.role}))
    db.commit()
    return _row(u)


@router.patch("/{user_id}")
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    old = {"name": u.name, "role": u.role, "active": u.active}
    losing_admin = u.role == "admin" and u.active and (
        (body.role is not None and body.role != "admin") or body.active is False
    )
    if losing_admin and _admin_count(db) <= 1:
        raise HTTPException(status_code=409, detail="There must be at least one active admin")
    if body.role is not None:
        if body.role not in ROLES:
            raise HTTPException(status_code=422, detail="Unknown role")
        u.role = body.role
    if body.name is not None and body.name.strip():
        u.name = body.name.strip()
    if body.active is not None:
        u.active = body.active
    changed_pw = False
    if body.password:
        _check_password(body.password)
        u.password_hash = hash_password(body.password)
        changed_pw = True
    db.add(AuditLog(table_name="users", record_id=u.id, action="update", changed_by=admin.id, old_value=old,
                    new_value={"name": u.name, "role": u.role, "active": u.active, "password_reset": changed_pw}))
    db.commit()
    return _row(u)
