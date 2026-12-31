from decimal import Decimal
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from app.reconcile import find_matching_docs, movement_remaining, reconcile_mvp
from app.models import (
    Base,
    MatchAllocation,
)
from data_test.test_data import (
    partner_ar,
    partner_ap,
    doc_open,
    doc_closed,
    doc_partner,
    mov_closed_ref,
    mov_fee,
    mov_partner,
    mov_ref,
)


def test_reconcilation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)
    with TestSessionLocal.begin() as session:
        session.add_all([partner_ap, partner_ar])
        session.flush()
        session.add_all([doc_open, doc_closed, doc_partner])
        session.add_all([mov_ref, mov_partner, mov_fee, mov_closed_ref])
        session.flush()
        docs = [doc_open, doc_closed, doc_partner]
        assert (find_matching_docs(docs, mov_ref, "out_invoice")) == doc_open
        assert find_matching_docs(docs, mov_partner, "in_invoice") == doc_partner
        assert find_matching_docs(docs, mov_fee, "in_invoice") is None
        assert find_matching_docs(docs, mov_closed_ref, "out_invoice") is None

        session.add(
            MatchAllocation(
                movement_id=mov_ref.id,
                document_id=doc_open.id,
                allocated_amount=Decimal("700.00"),
            )
        )
        session.flush()
        assert (movement_remaining(session, mov_ref)) == Decimal("300.00")
