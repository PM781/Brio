"""Placeholder version of seed.py, safe to commit — no real entity or machine names.

Copy this file to seed.py (gitignored) and put your real ENTITIES/MACHINES
list in, same as every other field here. Run from the backend folder:
    python seed.py
It asks for the admin's name, phone and password. Safe to run again: existing rows are skipped.
"""
import getpass

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.entity import Entity
from app.models.expense import ExpenseCategory
from app.models.material import Material
from app.models.user import User
from app.models.vehicle import Vehicle

# The legal entities whose transactions get tracked separately (e.g. your own company vs. a murugan's).
ENTITIES = ["Entity A", "Entity B"]

# (display name, vehicle_type code) -- the plant machines and site equipment
# tracked on the Production / Fuel readings screens.
MACHINES = [
    ("Crusher 1", "primary_crusher"),
    ("Crusher 2", "cone_crusher"),
    ("VSI", "vsi"),
    ("Loader 1", "loader"),
    ("Loader 2", "loader"),
    ("Excavator 1", "excavator"),
    ("Excavator 2", "excavator"),
    ("Excavator 3", "excavator"),
    ("Compressor", "compressor"),
]

# (name, category) -- generic material types common to any stone crushing unit
MATERIALS = [
    ("Boulders", "raw"),
    ("Dust", "finished"),
    ("6 MM", "finished"),
    ("12 MM", "finished"),
    ("20 MM", "finished"),
    ("40 MM", "finished"),
    ("Wet Mix", "finished"),
    ("M Sand", "finished"),
    ("C Sand", "finished"),
    ("P Sand", "finished"),
    ("P Sand Return", "finished"),
    ("Slurry", "finished"),
    ("Mixing", "finished"),
]

EXPENSE_CATEGORIES = [
    "Office Exp",
    "Site Exp",
    "Vehicle Spares",
    "Crusher & Plant Spares",
    "Food",
    "Petrol",
    "Own Diesel",
    "Murugan Diesel",
    "Monthly Pay",
    "Weekly Pay",
    "Monthly Pay/Advance",
    "Weekly Pay/Advance",
    "Crusher Labour Pay & Advance",
    "Plant Labour Payment",
    "Drillers Pay",
    "Purchases",
    "Bata",
    "Miscellaneous",
    "Cash Returns",
    "Vehicle Rent & Repairs",
]


def seed_reference(db):
    added = 0
    for name in ENTITIES:
        if not db.query(Entity).filter_by(name=name).first():
            db.add(Entity(name=name))
            added += 1
    for name, category in MATERIALS:
        if not db.query(Material).filter_by(name=name).first():
            db.add(Material(name=name, category=category))
            added += 1
    for name in EXPENSE_CATEGORIES:
        if not db.query(ExpenseCategory).filter_by(name=name).first():
            db.add(ExpenseCategory(name=name))
            added += 1
    for name, vtype in MACHINES:
        if not db.query(Vehicle).filter_by(vehicle_number=name).first():
            db.add(Vehicle(vehicle_number=name, vehicle_type=vtype))
            added += 1
    db.commit()
    print(f"Reference data: {added} new rows added.")


def create_admin(db):
    if db.query(User).filter_by(role="admin").first():
        print("An admin user already exists - skipping.")
        return
    print("\nCreate the first admin user")
    name = input("Name: ").strip()
    phone = input("Phone (used to log in): ").strip()
    password = getpass.getpass("Password (min 8 characters): ")
    if len(password) < 8 or not name or not phone:
        raise SystemExit("Name and phone are required, and the password needs at least 8 characters.")
    db.add(User(name=name, phone=phone, password_hash=hash_password(password), role="admin", active=True))
    db.commit()
    print(f"Admin '{name}' created.")


if __name__ == "__main__":
    session = SessionLocal()
    try:
        seed_reference(session)
        create_admin(session)
    finally:
        session.close()
