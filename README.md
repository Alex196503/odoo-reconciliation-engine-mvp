# odoo-reconciliation-engine

Idempotent Odoo JSON-2 sync, invoice matching, discrepancy flags, and CLI reconciliation reporting for `recon_odoo_app`.

## Architecture & Flow

1. **Fetch (`app/odoo.py`)**: Reads posted invoices (`account.move`), bank statement lines (`account.bank.statement.line`), and counterparties (`res.partner`) via the Odoo JSON-2 API (`Bearer` token) with field normalization.
2. **Idempotent Sync (`app/sync.py` + `app/upsert.py`)**: Upserts records by Odoo IDs (`odoo_partner_id`, `odoo_document_id`, `odoo_line_id`) using `SyncStats`, flushing `CounterParty` rows before mapping `counterparty_id`.
3. **Matching (`app/match.py`)**: Allocates bank movements to open `LedgerDocument` rows by normalized reference, full partner name, or partner tokens.
4. **Flags (`app/flags.py`)**: Detects discrepancies such as `PARTIAL_PAYMENT` and `OVERDUE`.
5. **Report (`app/report.py`)**: Prints document totals, bank allocation summary, and flags to stdout.


## Entity-Relationship Diagram (ERD)

<img width="1249" height="424" alt="image" src="https://github.com/user-attachments/assets/334fe453-75b0-4e42-a6bd-ac56bd056209" />
The ERD models partners, ledger documents, and bank movements used in reconciliation.
Each partner can be associated with multiple ledger documents.
Match allocations link bank movements to ledger documents and record allocated amounts.
Discrepancy flags capture issues related to a document or a movement.

## Testing

Unit tests live under `app/tests/` and use an isolated in-memory SQLite database (`create_engine("sqlite:///:memory:")`) so they never touch the configured database:

- `reconciliation_test.py` — reference/partner matching, no-match exceptions, and remaining movement calculation.
- `flags_test.py` — `PARTIAL_PAYMENT`, `OVERDUE`, `delta_amount` checks, and duplicate prevention on repeated runs.
- `upsert.py` (or `upsert_test.py`) — idempotent upserts for counterparties, ledger documents, and bank movements on isolated SQLite sessions.

End-to-end checks were also verified against Odoo (`INV/2026/00013` and `INV/2026/00014`) via `sync` → `flags` → `report`, confirming that payments only update `amount_residual` and trigger `PARTIAL_PAYMENT` once reconciled in Odoo.

```bash
python -m pytest -q app\tests
```

## Quick Start

```bash
python -m app.odoo
python -m app.sync
python -m app.reconcile
python -m app.flags
python -m app.report
```
## Roadmap / Future Improvements
**Reconciliation models & unallocated visibility**: Keep bank fees, opening balances, and prepayments unallocated rather than forcing invoice matches, but surface explicit review buckets/flags (e.g., UNMATCHED_MOVEMENT, BANK_FEE, OPENING_BALANCE, PREPAYMENT) instead of relying only on remaining amounts.

**Complete counterparty coverage in sync**: Fetch missing partner_id values referenced by bank lines (such as opening-balance contacts excluded by supplier_rank / customer_rank filters) via a targeted res.partner lookup.

**Credit notes & pagination**: Extend fetch_invoices to handle out_refund / in_refund cleanly and paginate automatically when the length of rows is equal to the limit.

Project status: **finished**
