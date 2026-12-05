"""Staff register, daily attendance, monthly payroll, and the labourer's own record."""
import calendar
import datetime as dt
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_module
from app.core.permissions import LABOURER_SEES_PAY
from app.core.security import hash_password
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.labour_payment import LabourPayment
from app.models.staff import Staff, StaffAttendance
from app.models.user import User

router = APIRouter()
GROUPS = ["staff", "plant", "crusher", "murugan"]


def _f(x):
    return float(x or 0)


def _month(m: str):
    try:
        y, mo = (int(x) for x in m.split("-"))
        first = dt.date(y, mo, 1)
    except Exception:
        raise HTTPException(status_code=422, detail="month must look like 2026-08")
    days = calendar.monthrange(y, mo)[1]
    return first, dt.date(y, mo, days), days


def _row(s: Staff):
    return {"id": s.id, "sl_no": s.sl_no, "name": s.name, "designation": s.designation, "group": s.group, "role": s.role,
            "phone": s.phone, "monthly_salary": s.monthly_salary, "active": s.active, "has_login": s.user_id is not None}


class StaffCreate(BaseModel):
    name: str
    designation: Optional[str] = None
    group: Literal["staff", "plant", "crusher", "murugan"] = "plant"
    phone: Optional[str] = None
    monthly_salary: Optional[Decimal] = None


class StaffUpdate(BaseModel):
    name: Optional[str] = None
    designation: Optional[str] = None
    phone: Optional[str] = None
    monthly_salary: Optional[Decimal] = None
    active: Optional[bool] = None


def _role_for(designation: Optional[str]) -> str:
    return "accountant" if (designation or "").strip().lower() == "accountant" else "labourer"


@router.get("/")
def list_staff(include_inactive: bool = False, db: Session = Depends(get_db), _=Depends(require_module("staff"))):
    q = db.query(Staff)
    if not include_inactive:
        q = q.filter(Staff.active.is_(True))
    return [_row(s) for s in q.order_by(Staff.sl_no.nulls_last(), Staff.id).all()]


@router.post("/", status_code=201, dependencies=[Depends(require_module("staff"))])
def add_staff(body: StaffCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not body.name.strip():
        raise HTTPException(status_code=422, detail="Name is required")
    nxt = (db.query(Staff).count() or 0) + 1
    s = Staff(sl_no=nxt, name=body.name.strip(), designation=(body.designation or "").strip() or None, group=body.group,
              role=_role_for(body.designation), phone=(body.phone or "").strip() or None, monthly_salary=body.monthly_salary)
    db.add(s)
    db.flush()
    db.add(AuditLog(table_name="staff", record_id=s.id, action="insert", changed_by=user.id,
                    new_value={"name": s.name, "designation": s.designation, "group": s.group}))
    db.commit()
    return _row(s)


@router.patch("/{staff_id}", dependencies=[Depends(require_module("staff"))])
def update_staff(staff_id: int, body: StaffUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.get(Staff, staff_id)
    if not s:
        raise HTTPException(status_code=404, detail="Staff member not found")
    old = _row(s)
    if body.phone is not None:
        phone = body.phone.strip()
        if phone and (not phone.isdigit() or len(phone) < 10):
            raise HTTPException(status_code=422, detail="Phone must be digits only, at least 10 long")
        if s.user_id:
            raise HTTPException(status_code=409, detail="This person already has a login. Change the phone on the Users page instead.")
        s.phone = phone or None
    if body.name is not None and body.name.strip():
        s.name = body.name.strip()
    if body.designation is not None:
        s.designation = body.designation.strip() or None
        s.role = _role_for(s.designation)
    if body.monthly_salary is not None:
        if body.monthly_salary < 0:
            raise HTTPException(status_code=422, detail="Salary cannot be negative")
        s.monthly_salary = body.monthly_salary
    if body.active is not None:
        s.active = body.active
    db.add(AuditLog(table_name="staff", record_id=s.id, action="update", changed_by=user.id, old_value=jsonable_encoder(old), new_value=jsonable_encoder(_row(s))))
    db.commit()
    return _row(s)


class LoginCreate(BaseModel):
    password: str


@router.post("/{staff_id}/login", status_code=201, dependencies=[Depends(require_module("staff"))])
def create_login(staff_id: int, body: LoginCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Give a staff member a login. The role follows the designation: accountants get 'accountant', everyone else 'labourer'."""
    s = db.get(Staff, staff_id)
    if not s:
        raise HTTPException(status_code=404, detail="Staff member not found")
    if s.user_id:
        raise HTTPException(status_code=409, detail="This person already has a login")
    if not s.phone:
        raise HTTPException(status_code=422, detail="Add a phone number first. It is used to log in.")
    if len(body.password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters")
    if db.query(User).filter(User.phone == s.phone).first():
        raise HTTPException(status_code=409, detail="That phone number already has a login")
    u = User(name=s.name, phone=s.phone, password_hash=hash_password(body.password), role=s.role, active=True)
    db.add(u)
    db.flush()
    s.user_id = u.id
    db.add(AuditLog(table_name="users", record_id=u.id, action="insert", changed_by=user.id,
                    new_value={"name": u.name, "phone": u.phone, "role": u.role, "staff_id": s.id}))
    db.commit()
    return {"user_id": u.id, "role": u.role}


# ---------------- attendance ----------------
class Mark(BaseModel):
    staff_id: int
    status: Literal["P", "A", "H"]


class DayMarks(BaseModel):
    date: dt.date
    marks: list[Mark]


@router.get("/attendance", dependencies=[Depends(require_module("attendance"))])
def day_attendance(date: dt.date, db: Session = Depends(get_db)):
    rows = db.query(StaffAttendance).filter(StaffAttendance.date == date).all()
    return {"date": date, "marks": {r.staff_id: r.status for r in rows}}


@router.post("/attendance", dependencies=[Depends(require_module("attendance"))])
def save_attendance(body: DayMarks, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.date > dt.date.today() + dt.timedelta(days=1):
        raise HTTPException(status_code=422, detail="Cannot mark attendance for a future date")
    ids = {m.staff_id for m in body.marks}
    valid = {i for (i,) in db.query(Staff.id).filter(Staff.id.in_(ids)).all()} if ids else set()
    existing = {a.staff_id: a for a in db.query(StaffAttendance).filter(StaffAttendance.date == body.date, StaffAttendance.staff_id.in_(ids)).all()} if ids else {}
    changed = 0
    for m in body.marks:
        if m.staff_id not in valid:
            continue
        a = existing.get(m.staff_id)
        if a:
            if a.status != m.status:
                a.status, a.marked_by = m.status, user.id
                changed += 1
        else:
            db.add(StaffAttendance(staff_id=m.staff_id, date=body.date, status=m.status, marked_by=user.id))
            changed += 1
    db.add(AuditLog(table_name="staff_attendance", record_id=0, action="update", changed_by=user.id,
                    new_value={"date": body.date.isoformat(), "marks_saved": changed}))
    db.commit()
    return {"saved": changed}


# ---------------- payroll ----------------
def _month_summary(db: Session, s: Staff, first: dt.date, last: dt.date, days: int, att: dict, pays: dict):
    marks = att.get(s.id, {})
    present = sum(1 for v in marks.values() if v == "P")
    half = sum(1 for v in marks.values() if v == "H")
    absent = sum(1 for v in marks.values() if v == "A")
    payable = present + 0.5 * half
    salary = _f(s.monthly_salary)
    earned = round(salary * payable / days, 2) if salary else 0.0
    p = pays.get(s.id, {"wages": 0.0, "advances": 0.0})
    return {"present": present, "half": half, "absent": absent, "marked": len(marks), "payable_days": payable,
            "salary": salary, "earned": earned, "advances": round(p["advances"], 2), "wages_paid": round(p["wages"], 2),
            "balance": round(earned - p["advances"] - p["wages"], 2)}


def _load_month(db: Session, first: dt.date, last: dt.date):
    att = {}
    for a in db.query(StaffAttendance).filter(StaffAttendance.date >= first, StaffAttendance.date <= last).all():
        att.setdefault(a.staff_id, {})[a.date] = a.status
    pays = {}
    for lp in db.query(LabourPayment).filter(LabourPayment.staff_id.isnot(None), LabourPayment.date >= first, LabourPayment.date <= last).all():
        p = pays.setdefault(lp.staff_id, {"wages": 0.0, "advances": 0.0})
        p["wages"] += _f(lp.amount)
        p["advances"] += _f(lp.advance_amount)
    return att, pays


@router.get("/payroll", dependencies=[Depends(require_module("payroll"))])
def payroll(month: str, group: Optional[str] = None, db: Session = Depends(get_db)):
    first, last, days = _month(month)
    att, pays = _load_month(db, first, last)
    q = db.query(Staff).filter(Staff.active.is_(True))
    if group:
        q = q.filter(Staff.group == group)
    rows, tot = [], {"earned": 0.0, "advances": 0.0, "wages_paid": 0.0, "balance": 0.0}
    for s in q.order_by(Staff.sl_no.nulls_last(), Staff.id).all():
        m = _month_summary(db, s, first, last, days, att, pays)
        rows.append({"id": s.id, "name": s.name, "designation": s.designation, "group": s.group, **m})
        for k in tot:
            tot[k] += m[k]
    return {"month": month, "days_in_month": days, "rows": rows, "totals": {k: round(v, 2) for k, v in tot.items()},
            "basis": "Earned = monthly salary x (present days + half days / 2) / calendar days in the month"}


@router.get("/me")
def my_record(month: str, db: Session = Depends(get_db), user: User = Depends(require_module("myrecord"))):
    s = db.query(Staff).filter(Staff.user_id == user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Your login is not linked to a staff record yet. Ask the office to link it.")
    first, last, days = _month(month)
    att, pays = _load_month(db, first, last)
    summary = _month_summary(db, s, first, last, days, att, pays)
    daily = [{"date": d, "status": st} for d, st in sorted(att.get(s.id, {}).items())]
    if not LABOURER_SEES_PAY:
        summary = {"present": summary["present"], "half": summary["half"], "absent": summary["absent"], "marked": summary["marked"]}
        return {"name": s.name, "designation": s.designation, "month": month, "days_in_month": days, "summary": summary,
                "attendance": daily, "payments": [], "pay_hidden": True}
    payments = (db.query(LabourPayment).filter(LabourPayment.staff_id == s.id, LabourPayment.date >= first, LabourPayment.date <= last)
                .order_by(LabourPayment.date.desc()).all())
    return {"name": s.name, "designation": s.designation, "month": month, "days_in_month": days, "summary": summary, "attendance": daily,
            "payments": [{"date": p.date, "wages": p.amount, "advance": p.advance_amount, "mode": p.payment_mode, "remarks": p.remarks} for p in payments], "pay_hidden": False}
