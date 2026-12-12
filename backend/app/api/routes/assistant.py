"""Brio Assistant: forecasts computed locally from the unit's own numbers, plus written analysis from Claude.

The numbers (forecasts) never depend on the internet. Only the written answer does. Only aggregated figures are sent
to the AI service: no phone numbers, passwords, staff names or individual tickets.
"""
import calendar
import datetime as dt
from typing import Literal

import requests
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.routes import ledger, reports, stock
from app.core.config import settings
from app.core.timeutil import IST
from app.db.session import get_db

router = APIRouter()
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _today() -> dt.date:
    return dt.datetime.now(IST).date()


def _month_start(d: dt.date, back: int = 0) -> dt.date:
    y, m = d.year, d.month - back
    while m < 1:
        y, m = y - 1, m + 12
    return dt.date(y, m, 1)


def daily_series(db: Session, today: dt.date, months: int = 3):
    """[(date, tonnes_out, sales, expenses, produced)] for the last few months, up to today."""
    out = []
    for back in range(months - 1, -1, -1):
        first = _month_start(today, back)
        s = reports.summary(period="monthly", on=first, db=db, _=None)
        for i, t in enumerate(s["trend"]):
            d = first + dt.timedelta(days=i)
            if d <= today:
                out.append((d, t["tonnes_out"], t["sales"], t["expenses"], t["produced"]))
    return out


def _slope(ys):
    n = len(ys)
    if n < 3:
        return 0.0
    xs = range(n)
    mx, my = (n - 1) / 2, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else 0.0


def _avg(ys):
    return sum(ys) / len(ys) if ys else 0.0


def forecast(db: Session):
    today = _today()
    series = daily_series(db, today)
    active_days = sum(1 for r in series if r[1] > 0 or r[2] > 0)
    metrics = {"tonnes_out": 1, "sales": 2, "expenses": 3, "produced": 4}
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    remaining = days_in_month - today.day
    mstart = today.replace(day=1)
    result = {"as_of": today.isoformat(), "data_days": len(series), "active_days": active_days, "metrics": {}}
    for name, idx in metrics.items():
        ys = [r[idx] for r in series]
        last14, last28 = ys[-14:], ys[-28:]
        base, slope = _avg(last14), _slope(last28)
        nxt = [max(0.0, base + slope * (k + 1)) for k in range(7)]
        mtd = sum(r[idx] for r in series if r[0] >= mstart)
        result["metrics"][name] = {
            "avg_per_day_last7": round(_avg(ys[-7:]), 2), "avg_per_day_last14": round(base, 2),
            "trend_per_day": round(slope, 3), "next7_total": round(sum(nxt), 2),
            "next7_daily": [round(v, 2) for v in nxt],
            "month_to_date": round(mtd, 2), "month_end_projection": round(mtd + base * remaining, 2),
        }
    result["confidence"] = "low" if active_days < 14 else ("medium" if active_days < 45 else "good")
    result["method"] = ("Next 7 days = average of the last 14 days adjusted by the linear trend of the last 28 days. "
                        "Month-end = month to date + recent daily average x remaining days.")
    return result


def business_context(db: Session):
    today = _today()
    ctx = {"today": today.isoformat(), "forecast": forecast(db)}
    for label, period in (("today", "daily"), ("this_week", "weekly"), ("this_month", "monthly"), ("this_year_by_month", "annual")):
        s = reports.summary(period=period, on=today, db=db, _=None)
        ctx[label] = {"totals": s["totals"], "materials": s["materials"][:8], "expenses": s["expenses"][:8],
                      "trend": s["trend"] if period == "annual" else None}
    prev = _month_start(today, 1)
    ctx["last_month"] = reports.summary(period="monthly", on=prev, db=db, _=None)["totals"]
    st = stock.stock_position(on=today, db=db, _=None)
    ctx["stock_tonnes"] = [{"material": m.get("material") or m.get("name"), "stock": m.get("stock")} for m in st["materials"]]
    od = ledger.outstanding(db=db, _=None)
    ctx["outstanding"] = {"total": od["total_outstanding"], "top_parties": [{"party": p["party"], "balance": p["balance"]} for p in od["parties"][:5]]}
    return ctx


SYSTEM = (
    "You are Brio Assistant, an analyst built into a stone crushing unit's production management system. "
    "You answer using ONLY the JSON business data provided. Quantities are in tonnes, money in rupees (use Indian digit grouping, e.g. 12,34,567). "
    "When asked for predictions, use the supplied 'forecast' block, say plainly that these are estimates from recent trends, "
    "state the confidence level and how many days of data they rest on, and mention what could change them (rain, breakdowns, demand). "
    "If the data is too thin to say something, say so instead of guessing. Never invent figures. "
    "Be concise: short paragraphs or a few bullets, no filler."
)


class Msg(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ChatIn(BaseModel):
    messages: list[Msg] = Field(min_length=1, max_length=12)


def _inr(x):
    return f"₹{x:,.0f}"


def offline_summary(fc: dict) -> str:
    m = fc["metrics"]
    return (
        f"Offline outlook (as of {fc['as_of']}, confidence: {fc['confidence']}, based on {fc['active_days']} active days).\n"
        f"- Next 7 days: about {m['tonnes_out']['next7_total']:,.0f} t dispatched and {_inr(m['sales']['next7_total'])} in sales.\n"
        f"- This month so far: {m['tonnes_out']['month_to_date']:,.0f} t and {_inr(m['sales']['month_to_date'])}; "
        f"projected to reach about {m['tonnes_out']['month_end_projection']:,.0f} t and {_inr(m['sales']['month_end_projection'])} by month end.\n"
        f"- Expenses are projected at {_inr(m['expenses']['month_end_projection'])} for the month.\n"
        "The written analysis needs the AI service (internet and an API key)."
    )


def _ai_configured() -> bool:
    return bool(settings.GEMINI_API_KEY) or bool(settings.ANTHROPIC_API_KEY)


@router.get("/outlook")
def outlook(db: Session = Depends(get_db)):
    return {"ai_configured": _ai_configured(), "forecast": forecast(db)}


def _call_gemini(system: str, messages: list[Msg]) -> str:
    # Gemini has no separate "system" field on this endpoint version; it takes a system_instruction
    # block instead, and uses role "model" where Anthropic/OpenAI use "assistant".
    contents = [{"role": ("model" if m.role == "assistant" else "user"), "parts": [{"text": m.content}]} for m in messages]
    r = requests.post(
        GEMINI_URL.format(model=settings.GEMINI_MODEL),
        params={"key": settings.GEMINI_API_KEY},
        json={
            "system_instruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {"maxOutputTokens": 900},
        },
        timeout=45,
    )
    if r.status_code != 200:
        detail = ""
        try:
            detail = r.json().get("error", {}).get("message", "")
        except Exception:
            pass
        raise RuntimeError(f"AI service returned {r.status_code}. {detail}".strip())
    data = r.json()
    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts).strip()


def _call_anthropic(system: str, messages: list[Msg]) -> str:
    r = requests.post(
        ANTHROPIC_URL,
        headers={"x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": settings.ANTHROPIC_MODEL, "max_tokens": 900, "system": system,
              "messages": [{"role": m.role, "content": m.content} for m in messages]},
        timeout=45,
    )
    if r.status_code != 200:
        detail = ""
        try:
            detail = r.json().get("error", {}).get("message", "")
        except Exception:
            pass
        raise RuntimeError(f"AI service returned {r.status_code}. {detail}".strip())
    return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text").strip()


@router.post("/chat")
def chat(body: ChatIn, db: Session = Depends(get_db)):
    fc = forecast(db)
    if not _ai_configured():
        return {"reply": offline_summary(fc), "ai_used": False, "note": "No AI key is set on the server, so this is the numbers-only outlook."}
    ctx = business_context(db)
    import json
    system = SYSTEM + "\n\nBUSINESS DATA (JSON):\n" + json.dumps(ctx, default=str)
    try:
        # Gemini first if both happen to be set — it's the free one, meant for the review deployment.
        reply = _call_gemini(system, body.messages) if settings.GEMINI_API_KEY else _call_anthropic(system, body.messages)
        return {"reply": reply or offline_summary(fc), "ai_used": True, "note": None}
    except Exception as e:  # no internet, bad key, timeout...
        return {"reply": offline_summary(fc), "ai_used": False, "note": f"Could not reach the AI service ({e}). Showing the numbers-only outlook."}
