from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, String, DateTime, func
from decimal import Decimal
from sqlalchemy.orm import DeclarativeBase, mapped_column, relationship
from sqlalchemy.orm import Mapped
import datetime

class Base(DeclarativeBase):
    pass

class CounterParty(Base):
    __tablename__ = "counterparties"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(50), default="AP")
    address: Mapped[str | None] = mapped_column(String(100), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    odoo_partner_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    payment_terms_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    documents: Mapped[list["LedgerDocument"]] = relationship(
        back_populates="counterparty",
        passive_deletes=True,
    )

class LedgerDocument(Base):
    __tablename__ = "ledger_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    odoo_document_id: Mapped[int] = mapped_column(Integer, nullable=True)
    document_type: Mapped[str] = mapped_column(String(50))
    amount_total: Mapped[Decimal] = mapped_column(Numeric(precision=10, scale=2), nullable=True)
    amount_residual: Mapped[Decimal] = mapped_column(Numeric(precision=10, scale=2), nullable=True)
    ref_normalized: Mapped[str | None] = mapped_column(String(100), nullable=True)
    due_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft")
    counterparty_id: Mapped[int | None] = mapped_column(ForeignKey("counterparties.id", ondelete="RESTRICT"), nullable=True)
    counterparty: Mapped[CounterParty | None] = relationship(back_populates="documents")
    document_allocations: Mapped[list["MatchAllocation"]] = relationship(back_populates="document")
    discrepancy_flags: Mapped[list["DiscrepancyFlag"]] = relationship(back_populates="document")

class BankMovement(Base):
    __tablename__ = "bank_movements"
    id: Mapped[int] = mapped_column(primary_key=True)
    odoo_line_id: Mapped[int] = mapped_column(Integer, nullable=True)
    movement_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    signed_amount: Mapped[Decimal] = mapped_column(Numeric(precision=10, scale=2), nullable=True)
    label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft")
    movement_allocations: Mapped[list["MatchAllocation"]] = relationship(back_populates="movement")
    discrepancy_flags: Mapped[list["DiscrepancyFlag"]] = relationship(back_populates="movement")

class MatchAllocation(Base):
    __tablename__ = "match_allocations"
    id: Mapped[int] = mapped_column(primary_key=True)
    allocated_amount: Mapped[Decimal | None] = mapped_column(Numeric(precision=10, scale=2), nullable=True)
    type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("ledger_documents.id", ondelete="RESTRICT"), nullable=True
    )
    document: Mapped["LedgerDocument | None"] = relationship(back_populates="document_allocations")
    movement_id: Mapped[int | None] = mapped_column(
        ForeignKey("bank_movements.id", ondelete="RESTRICT"), nullable=True
    )
    movement: Mapped["BankMovement | None"] = relationship(back_populates="movement_allocations")

class DiscrepancyFlag(Base):
    __tablename__ = "discrepancy_flags"

    id: Mapped[int] = mapped_column(primary_key=True)
    rule_code: Mapped[str] = mapped_column(String(50))  # PARTIAL_PAYMENT | DUPLICATE_BILL | BANK_FEE | OVERDUE
    delta_amount: Mapped[Decimal | None] = mapped_column(Numeric(precision=10, scale=2), nullable=True)
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("ledger_documents.id", ondelete="RESTRICT"), nullable=True
    )
    document: Mapped["LedgerDocument | None"] = relationship(back_populates="discrepancy_flags")

    movement_id: Mapped[int | None] = mapped_column(
        ForeignKey("bank_movements.id", ondelete="RESTRICT"), nullable=True
    )
    movement: Mapped["BankMovement | None"] = relationship(back_populates="discrepancy_flags")