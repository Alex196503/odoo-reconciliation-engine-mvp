from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select

from sqlalchemy.orm import joinedload

from app.db import SessionLocal
from app.models import BankMovement, LedgerDocument, MatchAllocation


def find_matching_docs(
    docs: list[LedgerDocument], mov: BankMovement, expected_type: str
) -> LedgerDocument | None:
    label = (mov.label or "").lower()
    open_docs = [
        doc
        for doc in docs
        if doc.document_type == expected_type and Decimal(doc.amount_residual) > 0
    ]
    for doc in open_docs:
        if doc.ref_normalized and doc.ref_normalized.lower() in label:
            return doc

    for doc in open_docs:
        partner_name = (doc.counterparty.name if doc.counterparty else "").lower()
        if partner_name and partner_name in label:
            return doc

    for doc in open_docs:
        partner_name = (doc.counterparty.name if doc.counterparty else "").lower()
        tokens = [
            t
            for t in partner_name.replace(".", " ").split()
            if t not in {"sc", "sa", "srl", "s.r.l", "s.a"} and len(t) >= 3
        ]
        if tokens and all(t in label for t in tokens[:2]):
            return doc
    return None


def movement_remaining(session, movement: BankMovement) -> Decimal:
    already_allocated = session.scalar(
        select(
            func.coalesce(func.sum(MatchAllocation.allocated_amount), Decimal("0.00"))
        ).where(MatchAllocation.movement_id == movement.id)
    ) or Decimal("0.0")
    return abs(Decimal(movement.signed_amount)) - Decimal(already_allocated)


def reconcile_mvp() -> None:
    with SessionLocal.begin() as session:
        docs = session.scalars(
            select(LedgerDocument)
            .options(joinedload(LedgerDocument.counterparty))
            .where(LedgerDocument.amount_residual > 0)
            .order_by(LedgerDocument.due_date.asc(), LedgerDocument.id.asc())
        ).all()
        movements = session.scalars(select(BankMovement)).all()
        for mov in movements:
            rem = movement_remaining(session, mov)
            if rem <= 0:
                continue
            is_ap = Decimal(mov.signed_amount) < 0
            expected_type = "in_invoice" if is_ap else "out_invoice"
            doc = find_matching_docs(docs, mov, expected_type)
            if doc is None:
                continue
            allocated_amount = min(rem, Decimal(doc.amount_residual))
            session.add(
                MatchAllocation(
                    movement_id=mov.id,
                    document_id=doc.id,
                    allocated_amount=allocated_amount,
                )
            )
            doc.amount_residual = Decimal(doc.amount_residual) - allocated_amount


if __name__ == "__main__":
    reconcile_mvp()
