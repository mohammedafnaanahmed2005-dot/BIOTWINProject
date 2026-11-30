"""Tests for Multi-Agent orchestrator, missing API key fallback, and safety guards."""

from __future__ import annotations

from sqlalchemy.orm import sessionmaker

from src.agents.orchestrator import ask_biotwin_agents
from src.database.engine import Base, build_engine
from src.database.repository import get_user_biomarkers
from src.database.seed_demo import ensure_demo_user


def _make_demo_session():
    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)()
    demo_user = ensure_demo_user(session)
    session.commit()
    return session, demo_user


def test_orchestrator_runs_safely_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    session, demo_user = _make_demo_session()
    before_count = len(get_user_biomarkers(session, demo_user.id))

    resp = ask_biotwin_agents(session, demo_user.id, "How are my cholesterol and glucose trends?")
    assert resp.used_live_gemini is False
    assert "Safety Agent" in resp.agents_invoked
    assert "Biomarker Agent" in resp.agents_invoked
    assert "NOT a medical diagnosis" in resp.safety_review.safety_disclaimer
    assert len(resp.evidence_sources) >= 1
    # Ensure AI never overwrites or alters validated biomarkers
    assert len(get_user_biomarkers(session, demo_user.id)) == before_count


def test_safety_agent_flags_urgent_keywords(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    session, demo_user = _make_demo_session()
    resp = ask_biotwin_agents(session, demo_user.id, "I have chest pain right now")
    assert len(resp.safety_review.risk_flags) >= 1
