"""Tests for SQLAlchemy models, PBKDF2 auth, consent, export, deletion, and user isolation."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import sessionmaker

from src.auth.security import (
    authenticate_user,
    has_required_consents,
    hash_password,
    register_user,
    verify_password,
)
from src.database.engine import Base, build_engine
from src.database.repository import (
    delete_user_health_data,
    export_user_data_json,
    get_user_biomarkers,
    save_confirmed_health_record,
)
from src.database.seed_demo import ensure_demo_user


def _make_session():
    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)()


def test_password_hashing_and_verification():
    pw_hash = hash_password("SecurePass123!")
    assert pw_hash.startswith("pbkdf2_sha256$")
    assert verify_password("SecurePass123!", pw_hash) is True
    assert verify_password("WrongPass", pw_hash) is False


def test_user_registration_auth_and_isolation():
    session = _make_session()
    u1 = register_user(session, "alice@example.com", "Alice", "Pass1234", accepted_consent=True)
    u2 = register_user(session, "bob@example.com", "Bob", "Pass1234", accepted_consent=False)
    session.commit()

    assert authenticate_user(session, "alice@example.com", "Pass1234") is not None
    assert authenticate_user(session, "alice@example.com", "bad") is None
    assert has_required_consents(session, u1.id) is True
    assert has_required_consents(session, u2.id) is False

    # Save record only for Alice
    save_confirmed_health_record(
        session,
        u1.id,
        source_filename="alice_lab.csv",
        file_type="csv",
        record_date=date(2026, 5, 1),
        raw_text_excerpt="Glucose,92,mg/dL",
        biomarker_items=[
            {
                "name": "Glucose",
                "canonical_name": "glucose",
                "value": 92.0,
                "unit": "mg/dL",
                "organ_system": "Stomach",
            }
        ],
    )
    session.commit()

    assert len(get_user_biomarkers(session, u1.id)) == 1
    assert len(get_user_biomarkers(session, u2.id)) == 0

    exported = export_user_data_json(session, u1.id)
    assert "alice@example.com" in exported
    assert "Glucose" in exported

    delete_user_health_data(session, u1.id)
    session.commit()
    assert len(get_user_biomarkers(session, u1.id)) == 0


def test_demo_seeder_idempotent():
    session = _make_session()
    d1 = ensure_demo_user(session)
    session.commit()
    d2 = ensure_demo_user(session)
    assert d1.id == d2.id
    assert d1.is_demo is True
    assert len(get_user_biomarkers(session, d1.id)) == 36
