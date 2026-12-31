from decimal import Decimal
from app.models import CounterParty, LedgerDocument, BankMovement
from datetime import date, timedelta

# Upsert test - data needed
partners = [
    {"odoo_partner_id": 3, "name": "Moldovan Alex", "phone": "0752284427"},
    {"odoo_partner_id": 14, "name": "Moldovan Alex", "phone": "+40752284427"},
]

invoices = [
    {
        "odoo_document_id": 1,
        "ref_normalized": "S00013",
        "odoo_partner_id": 14,
        "document_type": "out_invoice",
        "status": "posted",
        "amount_total": Decimal("30.25"),
        "amount_residual": Decimal("30.25"),
        "due_date": None,
    }
]
movements = [
    {
        "odoo_line_id": 7,
        "label": "Prepayment",
        "signed_amount": Decimal("650.00"),
        "partner_id": 3,
    }
]

# Reconciliation test - data needed
partner_ar = CounterParty(odoo_partner_id=101, name="SC Alpha SRL", role="AR")
partner_ap = CounterParty(odoo_partner_id=102, name="wintercorn", role="AP")

doc_open = LedgerDocument(
    odoo_document_id=201,
    document_type="out_invoice",
    ref_normalized="INV-2001",
    amount_total=Decimal("1000.00"),
    amount_residual=Decimal("1000.00"),
    status="posted",
    counterparty_id=partner_ar.id,
    counterparty=partner_ar,
)
doc_closed = LedgerDocument(
    odoo_document_id=202,
    document_type="out_invoice",
    ref_normalized="INV-2002",
    amount_total=Decimal("500.00"),
    amount_residual=Decimal("0.00"),
    status="posted",
    counterparty_id=partner_ar.id,
    counterparty=partner_ar,
)
doc_partner = LedgerDocument(
    odoo_document_id=203,
    document_type="in_invoice",
    ref_normalized="BILL-9001",
    amount_total=Decimal("400.00"),
    amount_residual=Decimal("400.00"),
    status="posted",
    counterparty_id=partner_ap.id,
    counterparty=partner_ap,
)

mov_ref = BankMovement(
    odoo_line_id=301,
    label="Payment INV-2001",
    signed_amount=Decimal("1000.00"),
)
mov_partner = BankMovement(
    odoo_line_id=302,
    label="Wire transfer wintercorn",
    signed_amount=Decimal("-400.00"),
)
mov_fee = BankMovement(
    odoo_line_id=303,
    label="Bank Fees",
    signed_amount=Decimal("-50.00"),
)
mov_closed_ref = BankMovement(
    odoo_line_id=304,
    label="Late reference INV-2002",
    signed_amount=Decimal("500.00"),
)

# Flag test - data needed

partner = CounterParty(odoo_partner_id=101, name="SC Alpha SRL", role="AR")
today = date.today()
doc_partial_overdue = LedgerDocument(
    odoo_document_id=201,
    document_type="out_invoice",
    ref_normalized="INV-2001",
    amount_total=Decimal("1000.00"),
    amount_residual=Decimal("300.00"),
    due_date=today - timedelta(days=10),
    status="posted",
    counterparty=partner,
)
doc_current_ok = LedgerDocument(
    odoo_document_id=202,
    document_type="out_invoice",
    ref_normalized="INV-2002",
    amount_total=Decimal("500.00"),
    amount_residual=Decimal("0.00"),
    due_date=today + timedelta(days=15),
    status="posted",
    counterparty=partner,
)
