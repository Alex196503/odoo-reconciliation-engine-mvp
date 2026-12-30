from __future__ import annotations
import datetime
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import BankMovement, CounterParty, LedgerDocument
@dataclass
class SyncStats:
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    skipped: int = 0

def upsert_counterparties(session: Session, records: Iterable[dict]) -> SyncStats:
    stats = SyncStats()
    for rec in records:
        odoo_partner_id = rec.get("odoo_partner_id")
        if odoo_partner_id is None:
            stats.skipped += 1
            continue

        existing = session.scalar(
            select(CounterParty).where(
                CounterParty.odoo_partner_id == odoo_partner_id
            )
        )
        if existing is None:
            session.add(
                CounterParty(
                    odoo_partner_id=odoo_partner_id,
                    name=rec["name"],
                    role=rec.get("role", "AP"),
                    address=rec.get("address"),
                    phone=rec.get("phone"),
                    payment_terms_days=rec.get("payment_terms_days"),
                )
            )
            stats.inserted += 1
            continue

        changed = False
        for field in ("name", "role", "address", "phone", "payment_terms_days"):
            if field not in rec:
                continue

            new_val = rec[field]
            if field == "role" and new_val is None:
                new_val = "AP"
                changed = True
            if getattr(existing, field) != new_val:
                setattr(existing, field, new_val)
                changed = True

        if changed:
            stats.updated += 1
        else:
            stats.unchanged += 1

    return stats

def upsert_ledger_documents(session: Session, records: Iterable[dict]) -> SyncStats:
    stats = SyncStats()
    partner_rows = session.execute(
        select(CounterParty.odoo_partner_id, CounterParty.id).where(
            CounterParty.odoo_partner_id.is_not(None)
        )
    ).all()
    partner_map: dict[int, int] = {
        odoo_id: internal_id for odoo_id, internal_id in partner_rows
    }
    for rec in records:
        odoo_doc_id = rec.get("odoo_document_id")
        if odoo_doc_id is None:
            stats.skipped += 1
            continue
        odoo_partner_id = rec.get("odoo_partner_id")
        counterparty_id = (
            partner_map.get(odoo_partner_id) if odoo_partner_id is not None else None
        )

        due_date = rec.get("due_date")
        if isinstance(due_date, str):
            due_date = datetime.date.fromisoformat(due_date)
        amount_total =(Decimal(str(rec["amount_total"]))
                       if rec.get("amount_total") is not None else None)
        amount_residual = (
            Decimal(str(rec["amount_residual"]))
            if rec.get("amount_residual") is not None
            else None
        )
        existing = session.scalar(
            select(LedgerDocument).where(LedgerDocument.odoo_document_id == odoo_doc_id)
        )
        if existing is None:
            session.add(
                LedgerDocument(
                    odoo_document_id=odoo_doc_id,
                    document_type=rec["document_type"],
                    amount_total=amount_total,
                    amount_residual=amount_residual,
                    ref_normalized=rec.get("ref_normalized"),
                    due_date=due_date,
                    status=rec.get("status", "draft"),
                    counterparty_id=counterparty_id,
                )
            )
            stats.inserted +=1 
            continue
        updates = {
            "document_type": rec.get("document_type", existing.document_type),
            "amount_total": amount_total,
            "amount_residual": amount_residual,
            "ref_normalized": rec.get("ref_normalized"),
            "due_date": due_date,
            "status": rec.get("status", "draft"),
            "counterparty_id": counterparty_id,
        }
        changed = False
        for field, new_val in updates.items():
            if getattr(existing, field) != new_val:
                setattr(existing, field, new_val)
                changed = True
        if changed: 
            stats.updated += 1
        else:
            stats.unchanged += 1
    return stats

def upsert_bank_movements(session: Session, records: Iterable[dict]) -> SyncStats:
    stats = SyncStats()
    for rec in records:
        odoo_line_id = rec.get("odoo_line_id")
        if odoo_line_id is None:
            stats.skipped += 1
            continue
        signed_amount = (
            Decimal(str(rec["signed_amount"]))
            if rec.get("signed_amount") is not None
            else None
        )
        existing = session.scalar(
            select(BankMovement).where(BankMovement.odoo_line_id == odoo_line_id)
        )
        if existing is None:
            movement = BankMovement(
                odoo_line_id=odoo_line_id,
                movement_date=rec.get("movement_date"),
                signed_amount=signed_amount,
                label=rec.get("label"),
            )
            if "status" in rec:
                movement.status = rec["status"]
            session.add(movement)
            stats.inserted += 1
            continue
        updates = {
            "movement_date": rec.get("movement_date", existing.movement_date),
            "signed_amount": signed_amount,
            "label": rec.get("label"),
        }
        if "status" in rec:
            updates["status"] = rec["status"]
        changed = False
        for field, new_val in updates.items():
            if getattr(existing, field) != new_val:
                setattr(existing, field, new_val)
                changed = True
        if changed:
            stats.updated += 1
        else:
            stats.unchanged += 1
    return stats