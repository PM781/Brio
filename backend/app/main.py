from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from app.api.deps import require_module
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.routes import auth, tickets, expenses, reports, lookups, production, stock, ledger, diesel, corrections, labour, users, murugan, staff, assistant, sync

_is_prod = settings.ENV == "production"

app = FastAPI(
    title="Brio - Stone Crushing Unit Production Management",
    # Public API map is handy in dev, but handing an internet-facing attacker a full list of every
    # endpoint and field name for free isn't worth it. Keep it reachable over Tailscale instead if
    # you need it in production.
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

# The React dev server runs on a different port, so the browser needs CORS permission.
# The regex also covers phones/tablets opening the app via the laptop's LAN address.
# CORS_ALLOWED_ORIGINS (set on the public cloud deployment) adds the real domain on top of that —
# both are checked, a request only needs to match one.
_extra_origins = [o.strip() for o in settings.CORS_ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_extra_origins,
    allow_origin_regex=settings.CORS_LAN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# READ_ONLY (set on the public cloud deployment only): the cloud copy is a read replica fed by the
# site server's one-directional sync job, never a second writer. This blocks every mutating request
# except the sync job's own ingest route (which authenticates separately, by CLOUD_SYNC_API_KEY, not
# a user login) and auth/login itself — even an admin logged into the cloud site can't accidentally
# create data there that the site server will never know about.
_READ_ONLY_EXEMPT_PREFIXES = ("/sync/", "/auth/", "/health")


@app.middleware("http")
async def enforce_read_only(request: Request, call_next):
    if (
        settings.READ_ONLY
        and request.method not in ("GET", "HEAD", "OPTIONS")
        and not request.url.path.startswith(_READ_ONLY_EXEMPT_PREFIXES)
    ):
        return JSONResponse(status_code=403, content={"detail": "This is a read-only mirror. Make changes on the site server."})
    return await call_next(request)


app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(sync.router, prefix="/sync", tags=["sync"])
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
