import os
from typing import Any
from decimal import Decimal
import requests
from dotenv import load_dotenv
from app.utility_functions.utils import (
    clean_str,
    clean_decimal,
    clean_date,
    extract_partner_id,
)

load_dotenv()


def odoo_post(endpoint: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    base_url = os.environ["ODOO_DATABASE_URL"].rstrip("/")
    api_key = os.environ["ODOO_API_KEY"]

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(
            f"{base_url}/{endpoint.lstrip('/')}",
            headers=headers,
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        result = resp.json()
        if not isinstance(result, list) or not all(
            isinstance(record, dict) for record in result
        ):
            raise ValueError("Odoo search_read response must be a list of records.")
        return result
    except requests.RequestException as e:
        raise RuntimeError(f"Odoo request failed: {e}") from e


def fetch_invoices(limit: int = 200, offset: int = 0) -> list[dict[str, object]]:
    rows = odoo_post(
        "json/2/account.move/search_read",
        {
            "domain": [
                [
                    "move_type",
                    "in",
                    ["out_invoice", "in_invoice"],
                ],
                ["state", "=", "posted"],
            ],
            "fields": [
                "id",
                "name",
                "ref",
                "partner_id",
                "move_type",
                "state",
                "amount_total",
                "amount_residual",
                "invoice_date_due",
            ],
            "limit": limit,
            "offset": offset,
        },
    )

    invoices: list[dict[str, object]] = []
    for rec in rows:
        name = clean_str(rec.get("name"))
        ref = clean_str(rec.get("ref"))
        invoices.append(
            {
                "odoo_document_id": int(rec["id"]),
                "ref_normalized": ref or name,
                "odoo_partner_id": extract_partner_id(rec.get("partner_id")),
                "document_type": clean_str(rec.get("move_type")),
                "status": clean_str(rec.get("state")),
                "amount_total": clean_decimal(rec.get("amount_total")),
                "amount_residual": clean_decimal(rec.get("amount_residual")),
                "due_date": clean_date(rec.get("invoice_date_due")),
            }
        )

    return invoices


def fetch_bank_movements(limit: int = 150, offset: int = 0) -> list[dict[str, object]]:
    rows = odoo_post(
        "json/2/account.bank.statement.line/search_read",
        {
            "domain": [],
            "fields": [
                "id",
                "payment_ref",
                "name",
                "amount",
                "date",
                "partner_id",
            ],
            "limit": limit,
            "offset": offset,
        },
    )
    movements: list[dict[str, object]] = []
    for rec in rows:
        label = clean_str(rec.get("payment_ref")) or clean_str(rec.get("name")) or "-"
        movements.append(
            {
                "odoo_line_id": int(rec["id"]),
                "label": label,
                "signed_amount": clean_decimal(rec.get("amount")) or Decimal("0.00"),
                "movement_date": clean_date(rec.get("date")),
                "partner_id": extract_partner_id(rec.get("partner_id")),
            }
        )
    return movements


def fetch_partners(limit: int = 200, offset: int = 0) -> list[dict[str, object]]:
    rows = odoo_post(
        "json/2/res.partner/search_read",
        {
            "domain": [
                "|",
                ["supplier_rank", ">", 0],
                ["customer_rank", ">", 0],
            ],
            "fields": [
                "id",
                "name",
                "phone",
                "street",
                "vat",
                "supplier_rank",
                "customer_rank",
            ],
            "limit": limit,
            "offset": offset,
        },
    )
    partners: list[dict[str, object]] = []
    for rec in rows:
        name = clean_str(rec.get("name")) or "-"
        is_supplier = int(rec.get("supplier_rank") or 0) > 0
        is_customer = int(rec.get("customer_rank") or 0) > 0
        if not is_supplier and not is_customer:
            raise ValueError(
                f"Odoo partner {rec.get('id')} has no supplier or customer role."
            )
        role = (
            "AP/AR"
            if is_supplier and is_customer
            else "AP"
            if is_supplier
            else "AR"
        )
        partners.append(
            {
                "odoo_partner_id": int(rec["id"]),
                "name": name,
                "role": role,
                "phone": clean_str(rec.get("phone")),
                "address": clean_str(rec.get("street")),
                "vat": clean_str(rec.get("vat")),
            }
        )
    return partners

if __name__ == "__main__":
    print(fetch_invoices())
    print(fetch_bank_movements())
    print(fetch_partners())
    