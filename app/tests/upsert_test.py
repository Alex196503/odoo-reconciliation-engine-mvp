from decimal import Decimal
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from app.models import BankMovement, Base, CounterParty, LedgerDocument
from app.upsert import (
    upsert_bank_movements,
    upsert_counterparties,
    upsert_ledger_documents,
)
from data_test.test_data import invoices, movements, partners


def test_upsert():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)

    with TestSessionLocal.begin() as session:
        p_stats_1 = upsert_counterparties(session, partners)
        session.flush()
        l_stats_1 = upsert_ledger_documents(session, invoices)
        m_stats_1 = upsert_bank_movements(session, movements)
        assert p_stats_1.inserted == 2
        assert l_stats_1.inserted == 1
        assert m_stats_1.inserted == 1

        p_stats_2 = upsert_counterparties(session, partners)
        session.flush()
        l_stats_2 = upsert_ledger_documents(session, invoices)
        m_stats_2 = upsert_bank_movements(session, movements)

        assert p_stats_2.inserted == 0 and p_stats_2.unchanged == 2
        assert l_stats_2.inserted == 0 and l_stats_2.unchanged == 1
        assert m_stats_2.inserted == 0 and m_stats_2.unchanged == 1

        doc = session.scalar(
            select(LedgerDocument).where(LedgerDocument.odoo_document_id == 1)
        )
        partner_14 = session.scalar(
            select(CounterParty).where(CounterParty.odoo_partner_id == 14)
        )

        assert doc is not None and partner_14 is not None
        assert doc.counterparty_id == partner_14.id
        assert session.query(BankMovement).count() == 1
