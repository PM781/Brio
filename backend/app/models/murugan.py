from sqlalchemy import Column, Integer, String, Numeric, Date

from app.db.base import Base

# This tracks a specific outside murugan who supplies boulders. Their account
# (explosives, fuel issued to their transport, and payments) is tracked as its
# own module rather than folded into the generic vendor/ledger tables — matches
# how the business actually keeps this data separate today.


class MuruganExplosivesOrder(Base):
    __tablename__ = "murugan_explosives_orders"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    thota_box = Column(Integer, default=0)
    booster = Column(Integer, default=0)
    nonel_3mtr = Column(Integer, default=0)
    nonel_4mtr = Column(Integer, default=0)
    no_ed = Column(Integer, default=0)
    solar_ed = Column(Integer, default=0)


class MuruganFuelIssue(Base):
    __tablename__ = "murugan_fuel_issues"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    issuer = Column(String, nullable=True)
    receiver = Column(String, nullable=True)
    litres = Column(Numeric, nullable=False)
    rate = Column(Numeric, nullable=True)
    amount = Column(Numeric, nullable=True)


class MuruganPayment(Base):
    __tablename__ = "murugan_payments"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    cash_amount = Column(Numeric, default=0)
    phonepe_amount = Column(Numeric, default=0)
    total_amount = Column(Numeric, nullable=False)
    kind = Column(String, nullable=False, server_default="payment")  # "payment" | "gst" (GST/RTGS payments are kept apart)
    remarks = Column(String, nullable=True)


class MuruganLabourPayment(Base):
    __tablename__ = "murugan_labour_payments"  # source: TUPIL sheet

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    cash_amount = Column(Numeric, default=0)
    phonepe_amount = Column(Numeric, default=0)
    total_amount = Column(Numeric, nullable=False)


class MuruganRate(Base):
    """Rates used on the monthly statement. The latest row with effective_from <= the month applies."""
    __tablename__ = "murugan_rates"

    id = Column(Integer, primary_key=True)
    item = Column(String, nullable=False)  # boulders|diesel|gel|connector|nonel_3mtr|nonel_4mtr|no_ed|solar_ed
    effective_from = Column(Date, nullable=False)
    rate = Column(Numeric, nullable=False)


class MuruganOpening(Base):
    """What we owed the murugan at the start of `month_start` (negative = the murugan owed us)."""
    __tablename__ = "murugan_opening"

    id = Column(Integer, primary_key=True)
    month_start = Column(Date, nullable=False)
    amount = Column(Numeric, nullable=False)


class MuruganService(Base):
    """Work the murugan did for us and is paid for: excavator hours, shifting loads, drilling, soil lifting."""
    __tablename__ = "murugan_services"

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    kind = Column(String, nullable=False)  # "machine_hours" | "shifting" | "drilling" | "other"
    quantity = Column(Numeric, nullable=False)
    rate = Column(Numeric, nullable=False)
    amount = Column(Numeric, nullable=False)
    remarks = Column(String, nullable=True)
