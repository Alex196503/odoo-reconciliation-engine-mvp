from __future__ import annotations

import datetime
from decimal import Decimal

from sqlalchemy import select

from app.db import SessionLocal
from app.models import BankMovement, CounterParty, LedgerDocument


def seed_data() -> None:
    today = datetime.date.today()
    partners = [
        {
            "odoo_partner_id": 101,
            "name": "AROBS TRANSILVANIA SOFTWARE SA",
            "role": "AP",
            "payment_terms_days": 30,
        },
        {
            "odoo_partner_id": 102,
            "name": "SC ALL TOP ONE SRL",
            "role": "AR",
            "payment_terms_days": 15,
        },
    ]
    partner_ids: dict[int, int] = {}
    documents_by_odoo_id: dict[int, dict] = {}
    with SessionLocal.begin() as session:
        for p in partners:
            existing = session.scalar(
                select(CounterParty).where(
                    CounterParty.odoo_partner_id == p["odoo_partner_id"]
                )
            )
            if existing is None:
                existing = CounterParty(**p)
                session.add(existing)
                session.flush()
            partner_ids[p["odoo_partner_id"]] = existing.id
        documents = [
            {
                "odoo_document_id": 1001,
                "counterparty_id": partner_ids[101],
                "document_type": "in_invoice",
                "amount_total": Decimal("1000.00"),
                "amount_residual": Decimal("1000.00"),
                "ref_normalized": "INV-1001",
                "due_date": today + datetime.timedelta(days=10),
                "status": "posted",
            },
            {
                "odoo_document_id": 1002,
                "counterparty_id": partner_ids[102],
                "document_type": "out_invoice",
                "amount_total": Decimal("2000.00"),
                "amount_residual": Decimal("2000.00"),
                "ref_normalized": "INV-1002",
                "due_date": today + datetime.timedelta(days=7),
                "status": "posted",
            },
            {
                "odoo_document_id": 1003,
                "counterparty_id": partner_ids[101],
                "document_type": "in_invoice",
                "amount_total": Decimal("500.00"),
                "amount_residual": Decimal("500.00"),
                "ref_normalized": "INV-1003",
                "due_date": today - datetime.timedelta(days=12),
                "status": "posted",
            },
            {
                "odoo_document_id": 1004,
                "counterparty_id": partner_ids[102],
                "document_type": "out_invoice",
                "amount_total": Decimal("300.00"),
                "amount_residual": Decimal("300.00"),
                "ref_normalized": "INV-1004",
                "due_date": today - datetime.timedelta(days=1),
                "status": "posted",
            },
        ]

        for d in documents:
            existing = session.scalar(
                select(LedgerDocument).where(
                    LedgerDocument.odoo_document_id == d["odoo_document_id"]
                )
            )
            if existing is None:
                session.add(LedgerDocument(**d))
            documents_by_odoo_id[d["odoo_document_id"]] = d
        movements = [
            {
                "odoo_line_id": 5001,
                "signed_amount": Decimal("-1000.00"),
                "label": "Payment INV-1001 Arobs Transilvania Software",
                "status": "posted",
            },
            {
                "odoo_line_id": 5002,
                "signed_amount": Decimal("1200.00"),
                "label": "Partial Payment INV-1002 ALL TOP ONE SRL",
                "status": "posted",
            },
            {
                "odoo_line_id": 5003,
                "signed_amount": Decimal("-250.00"),
                "label": "Partial payment INV-1003 Arobs Transilvania Software",
                "status": "posted",
            },
        ]
        for m in movements:
            existing = session.scalar(
                select(BankMovement).where(
                    BankMovement.odoo_line_id == m["odoo_line_id"]
                )
            )
            if existing is None:
                session.add(BankMovement(**m))


if __name__ == "__main__":
    seed_data()
