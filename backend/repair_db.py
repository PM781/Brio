"""One-time repair: creates any tables that don't exist yet, adds any columns that are missing on
existing tables, and tells Alembic the database is caught up. Safe to run more than once.

Run from the backend folder:
    python repair_db.py
"""
import sys

from sqlalchemy import text

sys.path.insert(0, ".")
from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402

# (table, column, DDL type) for columns added by later migrations.
EXTRA_COLUMNS = [
    ("labour_payments", "staff_id", "INTEGER REFERENCES staff(id)"),
    ("murugan_payments", "kind", "VARCHAR NOT NULL DEFAULT 'payment'"),
    ("murugan_payments", "remarks", "VARCHAR"),
]

print("Creating any missing tables...")
Base.metadata.create_all(bind=engine)

with engine.begin() as conn:
    for table, column, ddl in EXTRA_COLUMNS:
        exists = conn.execute(text(
            "SELECT 1 FROM information_schema.columns WHERE table_name=:t AND column_name=:c"
        ), {"t": table, "c": column}).first()
        if not exists:
            print(f"Adding {table}.{column} ...")
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
        else:
            print(f"{table}.{column} already present.")

print("Done. Now run: python -m alembic stamp head")