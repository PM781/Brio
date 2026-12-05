import calendar
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.timeutil import IST
from app.db.session import get_db
from app.models.expense import Expense, ExpenseCategory
from app.models.material import Material
from app.models.labour_payment import LabourPayment
from app.models.production import ProductionEntry
from app.models.shift import Shift
from app.models.user import User
from app.models.weighbridge_ticket import WeighbridgeTicket

router = APIRouter()

Period = Literal["daily", "weekly", "monthly", "half_yearly", "annual"]


def period_window(period: str, anchor: date):
    """Return (start, end, label), both dates inclusive. Calendar-based, like the sheets
    (weeks run Monday to Sunday, years January to December)."""
    if period == "daily":
        return anchor, anchor, anchor.strftime("%a %d %b %Y")
    if period == "weekly":
        start = anchor - timedelta(days=anchor.weekday())
        end = start + timedelta(days=6)
        return start, end, f"{start.strftime('%d %b')} - {end.strftime('%d %b %Y')}"
    if period == "monthly":
        start = anchor.replace(day=1)
        end = anchor.replace(day=calendar.monthrange(anchor.year, anchor.month)[1])
        return start, end, anchor.strftime("%B %Y")
    if period == "half_yearly":
        if anchor.month <= 6:
            return date(anchor.year, 1, 1), date(anchor.year, 6, 30), f"Jan - Jun {anchor.year}"
        return date(anchor.year, 7, 1), date(anchor.year, 12, 31), f"Jul - Dec {anchor.year}"
    return date(anchor.year, 1, 1), date(anchor.year, 12, 31), str(anchor.year)


def to_local_date(ts: datetime) -> date:
    if ts.tzinfo is None:  # naive values are treated as local (IST) time
        return ts.date()
    return ts.astimezone(IST).date()


def bucket_keys(period: str, start: date, end: date):
    """Ordered (key, label) pairs for the trend table. Daily has no trend (it shows shifts)."""
    if period in ("weekly", "monthly"):
        d, out = start, []
        while d <= end:
            out.append((d.isoformat(), d.strftime("%a %d %b")))
            d += timedelta(days=1)
        return out
    if period in ("half_yearly", "annual"):
        out, y, m = [], start.year, start.month
        while (y, m) <= (end.year, end.month):
            out.append((f"{y}-{m:02d}", date(y, m, 1).strftime("%b %Y")))
            m += 1
            if m == 13:
                y, m = y + 1, 1
        return out
    return []


def bucket_of(period: str, d: date) -> str:
    return d.isoformat() if period in ("weekly", "monthly") else f"{d.year}-{d.month:02d}"


@router.get("/summary")
def summary(
    period: Period = "daily",
    on: Optional[date] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Production movement, sales and expenses for the daily/weekly/monthly/half-yearly/annual
    period containing the date `on` (default: today, IST)."""
    anchor = on or datetime.now(IST).date()
    start, end, label = period_window(period, anchor)

    start_dt = datetime.combine(start, time.min, tzinfo=IST)
    end_dt = datetime.combine(end + timedelta(days=1), time.min, tzinfo=IST)

    # A ticket belongs to the day it was loaded; created_at is the fallback.
    ts = func.coalesce(WeighbridgeTicket.load_weight_time, WeighbridgeTicket.created_at)
    ticket_rows = (
        db.query(
            ts.label("ts"),
            Material.name.label("material"),
            Material.category.label("mcat"),
            WeighbridgeTicket.direction,
            WeighbridgeTicket.net_weight,
            WeighbridgeTicket.amount,
            WeighbridgeTicket.payment_status,
            Shift.label.label("shift"),
        )
        .join(Material, Material.id == WeighbridgeTicket.material_id)
        .outerjoin(Shift, Shift.id == WeighbridgeTicket.shift_id)
        .filter(ts >= start_dt, ts < end_dt)
        .all()
    )
    expense_rows = (
        db.query(Expense.date, ExpenseCategory.name.label("category"), Expense.amount)
        .join(ExpenseCategory, ExpenseCategory.id == Expense.category_id)
        .filter(Expense.date >= start, Expense.date <= end)
        .all()
    )

    labour_rows = (
        db.query(LabourPayment.date, LabourPayment.amount, LabourPayment.advance_amount)
        .filter(LabourPayment.date >= start, LabourPayment.date <= end)
        .all()
    )

    production_rows = (
        db.query(ProductionEntry.date, Material.name.label("material"), Material.category.label("mcat"), ProductionEntry.tonnes)
        .join(Material, Material.id == ProductionEntry.material_id)
        .filter(ProductionEntry.date >= start, ProductionEntry.date <= end)
        .all()
    )

    keys = bucket_keys(period, start, end)
    trend = {k: {"label": lab, "tonnes_out": 0.0, "produced": 0.0, "sales": 0.0, "expenses": 0.0} for k, lab in keys}

    materials = defaultdict(lambda: {"tonnes": 0.0, "tickets": 0, "amount": 0.0})
    shifts = defaultdict(lambda: {"tonnes_out": 0.0, "tonnes_in": 0.0, "tickets": 0})
    totals = {
        "tonnes_out": 0.0, "tonnes_in": 0.0, "tickets_out": 0, "tickets_in": 0,
        "sales": 0.0, "paid": 0.0, "outstanding": 0.0, "expenses": 0.0,
        "tonnes_produced": 0.0, "tonnes_crushed": 0.0, "labour_paid": 0.0,
    }

    for r in ticket_rows:
        tonnes = float(r.net_weight or 0) / 1000  # weighbridge records kilograms
        amount = float(r.amount or 0)
        d = to_local_date(r.ts)
        s = shifts[r.shift or "Unassigned"]
        s["tickets"] += 1
        m = materials[(r.material, r.direction)]
        m["tonnes"] += tonnes
        m["tickets"] += 1
        if r.direction == "outbound":
            m["amount"] += amount
            s["tonnes_out"] += tonnes
            totals["tonnes_out"] += tonnes
            totals["tickets_out"] += 1
            totals["sales"] += amount
            if r.payment_status in ("credit", "outstanding"):
                totals["outstanding"] += amount
            else:
                totals["paid"] += amount
            b = trend.get(bucket_of(period, d))
            if b:
                b["tonnes_out"] += tonnes
                b["sales"] += amount
        else:
            s["tonnes_in"] += tonnes
            totals["tonnes_in"] += tonnes
            totals["tickets_in"] += 1

    produced = defaultdict(lambda: {"tonnes": 0.0, "category": ""})
    for r in production_rows:
        tonnes = float(r.tonnes or 0)
        p = produced[r.material]
        p["tonnes"] += tonnes
        p["category"] = r.mcat
        if r.mcat == "raw":  # a production entry for a raw material (boulders) means it was crushed
            totals["tonnes_crushed"] += tonnes
        else:
            totals["tonnes_produced"] += tonnes
            b = trend.get(bucket_of(period, r.date))
            if b:
                b["produced"] += tonnes

    categories = defaultdict(lambda: {"amount": 0.0, "count": 0})
    for r in expense_rows:
        amount = float(r.amount or 0)
        c = categories[r.category]
        c["amount"] += amount
        c["count"] += 1
        totals["expenses"] += amount
        b = trend.get(bucket_of(period, r.date))
        if b:
            b["expenses"] += amount

    for r in labour_rows:
        totals["labour_paid"] += float(r.amount or 0) + float(r.advance_amount or 0)

    totals["sales_minus_expenses"] = totals["sales"] - totals["expenses"]

    def r2(x):
        return round(x, 2)

    return {
        "period": period,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "label": label,
        "totals": {k: (r2(v) if isinstance(v, float) else v) for k, v in totals.items()},
        "materials": sorted(
            [
                {"material": k[0], "direction": k[1], "tonnes": round(v["tonnes"], 3),
                 "tickets": v["tickets"], "amount": r2(v["amount"])}
                for k, v in materials.items()
            ],
            key=lambda x: (x["direction"], -x["tonnes"]),
        ),
        "production": sorted(
            [{"material": k, "category": v["category"], "tonnes": round(v["tonnes"], 3)} for k, v in produced.items()],
            key=lambda x: -x["tonnes"],
        ),
        "by_shift": [
            {"shift": k, "tonnes_out": round(v["tonnes_out"], 3), "tonnes_in": round(v["tonnes_in"], 3),
             "tickets": v["tickets"]}
            for k, v in sorted(shifts.items())
        ],
        "expenses": sorted(
            [{"category": k, "amount": r2(v["amount"]), "count": v["count"]} for k, v in categories.items()],
            key=lambda x: -x["amount"],
        ),
        "trend": [
            {"label": v["label"], "tonnes_out": round(v["tonnes_out"], 3),
             "produced": round(v["produced"], 3), "sales": r2(v["sales"]), "expenses": r2(v["expenses"])}
            for v in trend.values()
        ],
    }
