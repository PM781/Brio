from sqlalchemy import Column, Integer, String, Numeric, Date, ForeignKey, Boolean

from app.db.base import Base


class LedgerAccount(Base):
    __tablename__ = "ledger_accounts"

    id = Column(Integer, primary_key=True)
    party_name = Column(String, nullable=False)
    party_type = Column(String, nullable=False)  # "client" | "vendor"
    opening_balance = Column(Numeric, default=0)


class LedgerTransaction(Base):
    __tablename__ = "ledger_transactions"

    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("ledger_accounts.id"), nullable=False)
    ticket_id = Column(Integer, ForeignKey("weighbridge_tickets.id"), nullable=True)
    date = Column(Date, nullable=False)
    type = Column(String, nullable=False)  # "debit" | "credit"
    amount = Column(Numeric, nullable=False)
    payment_mode = Column(String, nullable=True)  # "cash" | "phonepe" | "rtgs"
    is_outstanding = Column(Boolean, default=False)  # flags pending/unpaid dues
    synced = Column(Boolean, default=False)
