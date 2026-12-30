from __future__ import annotations

from dataclasses import dataclass

from app.db import SessionLocal
from app.odoo import fetch_bank_movements, fetch_invoices, fetch_partners
from app.upsert import (
    SyncStats,
    upsert_bank_movements,
    upsert_counterparties,
    upsert_ledger_documents,
)


@dataclass
class SyncReport:
    partners: SyncStats
    invoices: SyncStats
    movements: SyncStats


def run_sync(limit: int = 200) -> SyncReport:
    partners = fetch_partners(limit=limit)
    invoices = fetch_invoices(limit=limit)
    movements = fetch_bank_movements(limit=limit)

    with SessionLocal.begin() as session:
        partner_stats = upsert_counterparties(session, partners)
        session.flush()
        invoice_stats = upsert_ledger_documents(session, invoices)
        movement_stats = upsert_bank_movements(session, movements)
    return SyncReport(
        partners=partner_stats,
        invoices=invoice_stats,
        movements=movement_stats,
    )


if __name__ == "__main__":
    report = run_sync()
    print(report)
