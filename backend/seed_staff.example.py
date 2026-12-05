"""Placeholder version of seed_staff.py, safe to commit — no real employee names.

Copy this file to seed_staff.py (gitignored) and put the real roster in.
Run from the backend folder:   python seed_staff.py
Anyone whose designation is "Accountant" gets the accountant role when a login is created; everyone else is a labourer.
"""
from app.db.session import SessionLocal
from app.models.staff import Staff

# (sl_no, name, designation, group)
LIST = [
    # Office / site staff
    (1, "Staff Member 1", "Accountant", "staff"),
    (2, "Staff Member 2", "Site supervisor", "staff"),
    (3, "Staff Member 3", "Plant supervisor", "staff"),
    (4, "Staff Member 4", "Mechanic", "staff"),
    # Plant labour
    (10, "Plant Labourer 1", "Mesthri", "plant"),
    (11, "Plant Labourer 2", "Labour", "plant"),
    # Crusher labour
    (20, "Crusher Labourer 1", "Crusher operator", "crusher"),
    (21, "Crusher Labourer 2", "Crusher labour", "crusher"),
    # Contractor's team
    (30, "Contractor Owner", "Owner", "murugan"),
    (31, "Contractor Driver", "Driver", "murugan"),
]


def main():
    db = SessionLocal()
    have = {sl for (sl,) in db.query(Staff.sl_no).all()}
    added = 0
    for sl, name, desig, group in LIST:
        if sl in have:
            continue
        role = "accountant" if (desig or "").lower() == "accountant" else "labourer"
        db.add(Staff(sl_no=sl, name=name, designation=desig, group=group, role=role, active=True))
        added += 1
    db.commit()
    print(f"Added {added} staff, {len(LIST) - added} already present.")


if __name__ == "__main__":
    main()
