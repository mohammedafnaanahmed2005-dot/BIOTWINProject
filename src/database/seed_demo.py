"""Deterministic synthetic DEMO DATA seeder for BioTwin AI."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.auth.security import register_user
from src.database.models import (
    Biomarker,
    HealthRecord,
    TimelineEvent,
    User,
    WearableMetric,
    WellnessGoal,
)
from src.database.repository import update_user_profile

DEMO_EMAIL = "demo@biotwin.ai"
DEMO_PASSWORD = "DemoUser2026!"

# Four longitudinal lab snapshots clearly labelled DEMO DATA
_DEMO_LAB_PANELS = [
    (
        date(2025, 11, 15),
        "DEMO_Lab_Panel_2025_Q4.pdf",
        [
            ("Glucose", "glucose", 104.0, "mg/dL", 70.0, 99.0, "70 - 99 mg/dL", "Stomach"),
            ("Total Cholesterol", "total_cholesterol", 214.0, "mg/dL", 125.0, 200.0, "< 200 mg/dL", "Heart"),
            ("HDL Cholesterol", "hdl", 46.0, "mg/dL", 40.0, 90.0, ">= 40 mg/dL", "Heart"),
            ("LDL Cholesterol", "ldl", 136.0, "mg/dL", 0.0, 100.0, "< 100 mg/dL", "Heart"),
            ("Triglycerides", "triglycerides", 162.0, "mg/dL", 0.0, 150.0, "< 150 mg/dL", "Liver"),
            ("Creatinine", "creatinine", 0.96, "mg/dL", 0.70, 1.30, "0.70 - 1.30 mg/dL", "Kidneys"),
            ("ALT", "alt", 34.0, "U/L", 7.0, 56.0, "7 - 56 U/L", "Liver"),
            ("AST", "ast", 29.0, "U/L", 10.0, 40.0, "10 - 40 U/L", "Liver"),
            ("Hemoglobin", "hemoglobin", 14.3, "g/dL", 13.5, 17.5, "13.5 - 17.5 g/dL", "Lungs"),
        ],
    ),
    (
        date(2026, 2, 18),
        "DEMO_Lab_Panel_2026_Q1.pdf",
        [
            ("Glucose", "glucose", 98.0, "mg/dL", 70.0, 99.0, "70 - 99 mg/dL", "Stomach"),
            ("Total Cholesterol", "total_cholesterol", 202.0, "mg/dL", 125.0, 200.0, "< 200 mg/dL", "Heart"),
            ("HDL Cholesterol", "hdl", 49.0, "mg/dL", 40.0, 90.0, ">= 40 mg/dL", "Heart"),
            ("LDL Cholesterol", "ldl", 125.0, "mg/dL", 0.0, 100.0, "< 100 mg/dL", "Heart"),
            ("Triglycerides", "triglycerides", 144.0, "mg/dL", 0.0, 150.0, "< 150 mg/dL", "Liver"),
            ("Creatinine", "creatinine", 0.94, "mg/dL", 0.70, 1.30, "0.70 - 1.30 mg/dL", "Kidneys"),
            ("ALT", "alt", 29.0, "U/L", 7.0, 56.0, "7 - 56 U/L", "Liver"),
            ("AST", "ast", 26.0, "U/L", 10.0, 40.0, "10 - 40 U/L", "Liver"),
            ("Hemoglobin", "hemoglobin", 14.5, "g/dL", 13.5, 17.5, "13.5 - 17.5 g/dL", "Lungs"),
        ],
    ),
    (
        date(2026, 6, 10),
        "DEMO_Lab_Panel_2026_Q2.csv",
        [
            ("Glucose", "glucose", 93.0, "mg/dL", 70.0, 99.0, "70 - 99 mg/dL", "Stomach"),
            ("Total Cholesterol", "total_cholesterol", 191.0, "mg/dL", 125.0, 200.0, "< 200 mg/dL", "Heart"),
            ("HDL Cholesterol", "hdl", 53.0, "mg/dL", 40.0, 90.0, ">= 40 mg/dL", "Heart"),
            ("LDL Cholesterol", "ldl", 114.0, "mg/dL", 0.0, 100.0, "< 100 mg/dL", "Heart"),
            ("Triglycerides", "triglycerides", 122.0, "mg/dL", 0.0, 150.0, "< 150 mg/dL", "Liver"),
            ("Creatinine", "creatinine", 0.92, "mg/dL", 0.70, 1.30, "0.70 - 1.30 mg/dL", "Kidneys"),
            ("ALT", "alt", 25.0, "U/L", 7.0, 56.0, "7 - 56 U/L", "Liver"),
            ("AST", "ast", 24.0, "U/L", 10.0, 40.0, "10 - 40 U/L", "Liver"),
            ("Hemoglobin", "hemoglobin", 14.8, "g/dL", 13.5, 17.5, "13.5 - 17.5 g/dL", "Lungs"),
        ],
    ),
    (
        date(2026, 10, 20),
        "DEMO_Lab_Panel_2026_Q4.pdf",
        [
            ("Glucose", "glucose", 89.0, "mg/dL", 70.0, 99.0, "70 - 99 mg/dL", "Stomach"),
            ("Total Cholesterol", "total_cholesterol", 184.0, "mg/dL", 125.0, 200.0, "< 200 mg/dL", "Heart"),
            ("HDL Cholesterol", "hdl", 56.0, "mg/dL", 40.0, 90.0, ">= 40 mg/dL", "Heart"),
            ("LDL Cholesterol", "ldl", 105.0, "mg/dL", 0.0, 100.0, "< 100 mg/dL", "Heart"),
            ("Triglycerides", "triglycerides", 112.0, "mg/dL", 0.0, 150.0, "< 150 mg/dL", "Liver"),
            ("Creatinine", "creatinine", 0.91, "mg/dL", 0.70, 1.30, "0.70 - 1.30 mg/dL", "Kidneys"),
            ("ALT", "alt", 22.0, "U/L", 7.0, 56.0, "7 - 56 U/L", "Liver"),
            ("AST", "ast", 22.0, "U/L", 10.0, 40.0, "10 - 40 U/L", "Liver"),
            ("Hemoglobin", "hemoglobin", 15.0, "g/dL", 13.5, 17.5, "13.5 - 17.5 g/dL", "Lungs"),
        ],
    ),
]


def ensure_demo_user(session: Session) -> User:
    """Create or return the synthetic DEMO DATA user with longitudinal wellness records."""
    existing = session.scalar(select(User).where(User.email == DEMO_EMAIL))
    if existing is not None:
        return existing

    user = register_user(
        session,
        email=DEMO_EMAIL,
        username="Alex Rivera (DEMO)",
        password=DEMO_PASSWORD,
        accepted_consent=True,
        is_demo=True,
    )
    update_user_profile(
        session,
        user.id,
        full_name="Alex Rivera (DEMO DATA)",
        age=34,
        biological_sex="Male",
        height_cm=176.0,
        weight_kg=73.5,
        activity_level="Active",
    )

    for panel_date, filename, markers in _DEMO_LAB_PANELS:
        ftype = "csv" if filename.endswith(".csv") else "pdf"
        rec = HealthRecord(
            user_id=user.id,
            source_filename=filename,
            file_type=ftype,
            record_date=panel_date,
            raw_text_excerpt=f"DEMO DATA synthetic wellness panel ({filename})",
            status="confirmed",
            is_demo=True,
        )
        session.add(rec)
        session.flush()

        for name, canonical, val, unit, low, high, ref_text, organ in markers:
            session.add(
                Biomarker(
                    user_id=user.id,
                    health_record_id=rec.id,
                    name=name,
                    canonical_name=canonical,
                    value=val,
                    unit=unit,
                    original_value=val,
                    original_unit=unit,
                    ref_low=low,
                    ref_high=high,
                    ref_text=ref_text,
                    measured_at=panel_date,
                    organ_system=organ,
                    source=f"{filename} [DEMO DATA]",
                    confidence=1.0,
                    confirmed=True,
                    is_demo=True,
                )
            )

        session.add(
            TimelineEvent(
                user_id=user.id,
                event_date=panel_date,
                event_type="lab_panel",
                title=f"DEMO Lab Snapshot ({panel_date.isoformat()})",
                description=f"Synthetic wellness panel imported from {filename}.",
                organ_system="Heart",
                is_demo=True,
            )
        )

    # 30 days of synthetic wearable data
    start_day = date(2026, 10, 30)
    for i in range(30):
        d = start_day + timedelta(days=i)
        # Smooth deterministic variation
        wave = (i % 7) - 3
        session.add(
            WearableMetric(
                user_id=user.id,
                recorded_date=d,
                resting_hr=round(59.0 + (wave * 0.6), 1),
                hrv_ms=round(58.0 - (wave * 1.4), 1),
                sleep_hours=round(7.4 + ((i % 5) - 2) * 0.25, 2),
                steps=8200 + (i % 6) * 650,
                hydration_liters=round(2.3 + ((i % 4) * 0.15), 2),
                active_minutes=38 + (i % 5) * 6,
                is_demo=True,
            )
        )

    goals = [
        ("Daily Step Target", "Activity", 9500.0, 8950.0, "steps", "active"),
        ("Sleep Consistency", "Brain & Recovery", 7.5, 7.3, "hours", "active"),
        ("Daily Hydration", "Kidneys & Hydration", 2.6, 2.4, "L/day", "active"),
        ("Weekly Zone-2 Cardio", "Cardiovascular", 150.0, 135.0, "min/wk", "active"),
    ]
    for title, cat, target, current, unit, status in goals:
        session.add(
            WellnessGoal(
                user_id=user.id,
                title=title,
                category=cat,
                target_value=target,
                current_value=current,
                unit=unit,
                status=status,
            )
        )

    session.flush()
    return user
