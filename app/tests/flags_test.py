from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
import app.flags as flags
from app.models import Base, DiscrepancyFlag
from data_test.test_data import partner, doc_partial_overdue, doc_current_ok


def test_flagging(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)
    monkeypatch.setattr(flags, "SessionLocal", TestSessionLocal)

    with TestSessionLocal.begin() as session:
        session.add(partner)
        session.flush()

        session.add_all([doc_partial_overdue, doc_current_ok])
        session.flush()
        partial_overdue_id = doc_partial_overdue.id
        current_ok_id = doc_current_ok.id

    today = date.today()
    assert flags.detect_flags(as_of=today) == {
        "PARTIAL_PAYMENT": 1,
        "OVERDUE": 1,
    }
    assert flags.detect_flags(as_of=today) == {
        "PARTIAL_PAYMENT": 0,
        "OVERDUE": 0,
    }

    with TestSessionLocal() as session:
        flags_first = session.scalars(select(DiscrepancyFlag)).all()
        flag_types = {(flag.document_id, flag.rule_code) for flag in flags_first}
        assert (partial_overdue_id, "PARTIAL_PAYMENT") in flag_types
        assert (partial_overdue_id, "OVERDUE") in flag_types

        assert all(flag.document_id != current_ok_id for flag in flags_first)
        assert len(flags_first) == 2

        deltas = {flag.rule_code: flag.delta_amount for flag in flags_first}
        assert deltas == {
            "PARTIAL_PAYMENT": Decimal("700.00"),
            "OVERDUE": Decimal("300.00"),
        }

    engine.dispose()
