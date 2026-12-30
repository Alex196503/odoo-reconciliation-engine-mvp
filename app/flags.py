from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import BankMovement, DiscrepancyFlag, LedgerDocument


def add_flag(
    session: Session,
    rule_code: str,
    document: LedgerDocument | None = None,
    movement: BankMovement | None = None,
    delta_amount: Decimal | None = None,
) -> bool:
    doc_id = document.id if document is not None else None
    mov_id = movement.id if movement is not None else None
    if doc_id is None and mov_id is None:
        raise ValueError("add_flag requires at least a document or a movement.")
    stmt = select(DiscrepancyFlag).where(DiscrepancyFlag.rule_code == rule_code)
    stmt = stmt.where(
        DiscrepancyFlag.document_id.is_(None)
        if doc_id is None
        else DiscrepancyFlag.document_id == doc_id
    )
    stmt = stmt.where(
        DiscrepancyFlag.movement_id.is_(None)
        if mov_id is None
        else DiscrepancyFlag.movement_id == mov_id
    )
    existing = session.scalar(stmt)
    if existing is not None:
        return False
    session.add(
        DiscrepancyFlag(
            rule_code=rule_code,
            delta_amount=delta_amount,
            document_id=doc_id,
            movement_id=mov_id,
        )
    )
    return True


def detect_flags(as_of: date | None = None) -> dict[str, int]:
    ref_date = as_of or date.today()
    created = {"PARTIAL_PAYMENT": 0, "OVERDUE": 0}
    with SessionLocal.begin() as session:
        docs = session.scalars(
            select(LedgerDocument).where(LedgerDocument.status == "posted")
        ).all()
        for doc in docs:
            if doc.amount_total is None or doc.amount_residual is None:
                continue
            total = Decimal(doc.amount_total)
            residual = Decimal(doc.amount_residual)
            if Decimal("0.00") < residual < total:
                if add_flag(
                    session,
                    "PARTIAL_PAYMENT",
                    document=doc,
                    delta_amount=total - residual,
                ):
                    created["PARTIAL_PAYMENT"] += 1
            if residual > Decimal("0.00") and doc.due_date and doc.due_date < ref_date:
                if add_flag(session, "OVERDUE", document=doc, delta_amount=residual):
                    created["OVERDUE"] += 1
    return created


if __name__ == "__main__":
    summary = detect_flags()
    print(summary)
