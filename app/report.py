from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.db import SessionLocal
from app.models import BankMovement, DiscrepancyFlag, LedgerDocument, MatchAllocation


def print_report() -> None:
    zero = Decimal("0.00")
    with SessionLocal() as session:
        docs = session.scalars(
            select(LedgerDocument)
            .options(joinedload(LedgerDocument.counterparty))
            .order_by(LedgerDocument.id.asc())
        ).all()
        movements = session.scalars(
            select(BankMovement).order_by(BankMovement.id.asc())
        ).all()
        alloc_totals = dict(
            session.execute(
                select(
                    MatchAllocation.movement_id,
                    func.coalesce(func.sum(MatchAllocation.allocated_amount), zero),
                ).group_by(MatchAllocation.movement_id)
            ).all()
        )
        flags = session.scalars(
            select(DiscrepancyFlag)
            .options(joinedload(DiscrepancyFlag.document))
            .order_by(DiscrepancyFlag.id.asc())
        ).all()
    closed_docs = [d for d in docs if Decimal(d.amount_residual or zero) == zero]
    open_docs = [d for d in docs if Decimal(d.amount_residual or zero) > zero]
    total_residual = sum((Decimal(d.amount_residual or zero) for d in open_docs), zero)
    total_allocated = sum((Decimal(v or zero) for v in alloc_totals.values()), zero)

    print("=== RECONCILIATION REPORT ===")
    print(
        f"Documents: {len(docs)} total | {len(closed_docs)} closed | "
        f"{len(open_docs)} open | residual={total_residual:.2f}\n"
    )
    print(f"Movements: {len(movements)} total | allocated={total_allocated:.2f}")
    print(f"Flags:     {len(flags)} total\n")

    print("--- OPEN DOCUMENTS ---")
    for d in open_docs:
        partner = d.counterparty.name if d.counterparty else "-"
        print(
            f"  #{d.id} {d.ref_normalized or d.odoo_document_id} | {partner} | "
            f"total={Decimal(d.amount_total or zero):.2f} | res={Decimal(d.amount_residual):.2f} | "
            f"due={d.due_date}"
        )

    print("\n--- CLOSED DOCUMENTS ---")
    for d in closed_docs:
        partner = d.counterparty.name if d.counterparty else "-"
        print(
            f"  #{d.id} {d.ref_normalized or d.odoo_document_id} | {partner} | "
            f"total={Decimal(d.amount_total or zero):.2f} | res=0.00"
        )

    print("\n--- BANK MOVEMENTS ---")
    for m in movements:
        total_amount = abs(Decimal(m.signed_amount or zero))
        allocated_amount = Decimal(alloc_totals.get(m.id, zero))
        remaining_amount = total_amount - allocated_amount
        print(
            f"  #{m.id} {m.odoo_line_id} | amt={total_amount:.2f} | "
            f"alloc={allocated_amount:.2f} | rem={remaining_amount:.2f} | {m.label}"
        )

    print("\n--- DISCREPANCY FLAGS ---")
    if not flags:
        print("  (none)")
    for f in flags:
        ref = f.document.ref_normalized if f.document else "-"
        delta = f"{Decimal(f.delta_amount):.2f}" if f.delta_amount is not None else "-"
        print(
            f"  #{f.id} {f.rule_code} | doc={ref} (id={f.document_id}) | "
            f"mov={f.movement_id} | delta={delta}"
        )


if __name__ == "__main__":
    print_report()
