"""Tests for BioTwin Time Machine and What-If Wellness Simulator."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import sessionmaker

from src.analytics.simulator import ScenarioInput, evaluate_wellness_scenario
from src.analytics.time_machine import (
    compare_two_dates,
    get_available_measurement_dates,
    summarize_organ_deltas,
)
from src.database.engine import Base, build_engine
from src.database.repository import get_user_biomarkers
from src.database.seed_demo import ensure_demo_user


def test_time_machine_comparison():
    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)()
    demo_user = ensure_demo_user(session)
    session.commit()

    bms = get_user_biomarkers(session, demo_user.id)
    dates = get_available_measurement_dates(bms)
    assert len(dates) == 4

    rows = compare_two_dates(bms, date(2025, 11, 15), date(2026, 10, 20))
    assert len(rows) == 9
    glucose_row = next(r for r in rows if r.canonical_name == "glucose")
    assert glucose_row.previous_value == 104.0
    assert glucose_row.current_value == 89.0
    assert glucose_row.abs_diff == -15.0
    assert glucose_row.pct_diff is not None

    organ_map = summarize_organ_deltas(rows)
    assert "Heart" in organ_map
    assert "Liver" in organ_map


def test_what_if_simulator_bounds():
    res = evaluate_wellness_scenario(
        "Optimal",
        ScenarioInput(sleep_hours=8.0, daily_steps=10000, exercise_days_per_week=5, hydration_liters=2.5),
    )
    assert res.overall_wellness_index == 100.0
