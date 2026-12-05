from fastapi import Depends, FastAPI
from app.api.deps import require_module
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import auth, tickets, expenses, reports, lookups, production, stock, ledger, diesel, corrections, labour, users, murugan, staff, assistant

app = FastAPI(title="Brio - Stone Crushing Unit Production Management")

# The React dev server runs on a different port, so the browser needs CORS permission.
# The regex also covers phones/tablets opening the app via the laptop's LAN address.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+):\d+$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(tickets.router, prefix="/tickets", dependencies=[Depends(require_module("tickets"))], tags=["weighbridge tickets"])
app.include_router(expenses.router, prefix="/expenses", dependencies=[Depends(require_module("expenses"))], tags=["expenses"])
app.include_router(reports.router, prefix="/reports", dependencies=[Depends(require_module("reports"))], tags=["reports"])
app.include_router(lookups.router, prefix="/lookups", tags=["lookups"])
app.include_router(production.router, prefix="/production", dependencies=[Depends(require_module("production"))], tags=["production"])
app.include_router(stock.router, prefix="/stock", dependencies=[Depends(require_module("stock"))], tags=["stock"])
app.include_router(ledger.router, prefix="/ledger", dependencies=[Depends(require_module("outstanding"))], tags=["ledger"])
app.include_router(diesel.router, prefix="/diesel", dependencies=[Depends(require_module("diesel"))], tags=["diesel"])
app.include_router(labour.router, prefix="/labour", tags=["labour"], dependencies=[Depends(require_module("labour"))])
app.include_router(murugan.router, prefix="/murugan", dependencies=[Depends(require_module("murugan"))], tags=["murugan"])
app.include_router(staff.router, prefix="/staff", tags=["staff"])
app.include_router(assistant.router, prefix="/assistant", dependencies=[Depends(require_module("assistant"))], tags=["assistant"])
app.include_router(users.router, prefix="/users", dependencies=[Depends(require_module("users"))], tags=["users"])
app.include_router(corrections.router, prefix="/corrections", dependencies=[Depends(require_module("corrections"))], tags=["corrections"])


@app.get("/health")
def health_check():
    return {"status": "ok"}
