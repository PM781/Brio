from sqlalchemy.orm import declarative_base

Base = declarative_base()

# Import every model here so Alembic's autogenerate can see them.
from app.models import (  # noqa: E402, F401
    user,
    vehicle,
    material,
    entity,
    shift,
    weighbridge_ticket,
    expense,
    diesel_log,
    fuel_reading,
    labour_payment,
    staff,
    production,
    murugan,
    ledger,
    audit_log,
)
