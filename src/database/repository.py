"""User-isolated data access repository for BioTwin AI."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from src.database.models import (
    AgentInsight,
    Biomarker,
    ConsentRecord,
    EvidenceSource,
    HealthRecord,
    Profile,
    TimelineEvent,
    User,
    WearableMetric,
    WellnessGoal,
)


def get_user_by_id(session: Session, user_id: int) -> Optional[User]:
    return session.scalar(select(User).where(User.id == user_id))


def get_user_profile(session: Session, user_id: int) -> Optional[Profile]:
    return session.scalar(select(Profile).where(Profile.user_id == user_id))


def update_user_profile(
    session: Session,
    user_id: int,
    *,
    full_name: str,
    age: int,
    biological_sex: str,
    height_cm: float,
    weight_kg: float,
    activity_level: str,
) -> Profile:
    profile = get_user_profile(session, user_id)
    if profile is None:
        profile = Profile(user_id=user_id, full_name=full_name)
        session.add(profile)
    profile.full_name = full_name.strip() or "BioTwin User"
    profile.age = max(13, min(120, int(age)))
    profile.biological_sex = biological_sex
    profile.height_cm = max(80.0, min(250.0, float(height_cm)))
    profile.weight_kg = max(25.0, min(350.0, float(weight_kg)))
    profile.activity_level = activity_level
    session.flush()
    return profile


def get_user_biomarkers(
    session: Session,
    user_id: int,
    *,
    confirmed_only: bool = True,
    organ_system: Optional[str] = None,
) -> list[Biomarker]:
    stmt = select(Biomarker).where(Biomarker.user_id == user_id)
    if confirmed_only:
        stmt = stmt.where(Biomarker.confirmed.is_(True))
    if organ_system:
        stmt = stmt.where(Biomarker.organ_system == organ_system)
    stmt = stmt.order_by(Biomarker.measured_at.desc(), Biomarker.id.desc())
    return list(session.scalars(stmt))


def get_latest_biomarkers_by_name(session: Session, user_id: int) -> dict[str, Biomarker]:
    """Return the most recent confirmed biomarker per canonical_name for a user."""
    rows = get_user_biomarkers(session, user_id, confirmed_only=True)
    latest: dict[str, Biomarker] = {}
    for row in rows:
        if row.canonical_name not in latest:
            latest[row.canonical_name] = row
    return latest


def get_user_wearables(session: Session, user_id: int, limit: int = 90) -> list[WearableMetric]:
    stmt = (
        select(WearableMetric)
        .where(WearableMetric.user_id == user_id)
        .order_by(WearableMetric.recorded_date.desc())
        .limit(limit)
    )
    return list(session.scalars(stmt))


def get_user_goals(session: Session, user_id: int) -> list[WellnessGoal]:
    stmt = (
        select(WellnessGoal)
        .where(WellnessGoal.user_id == user_id)
        .order_by(WellnessGoal.id.asc())
    )
    return list(session.scalars(stmt))


def upsert_wellness_goal(
    session: Session,
    user_id: int,
    *,
    title: str,
    category: str,
    target_value: float,
    current_value: float,
    unit: str,
    status: str = "active",
) -> WellnessGoal:
    goal = WellnessGoal(
        user_id=user_id,
        title=title.strip(),
        category=category.strip(),
        target_value=float(target_value),
        current_value=float(current_value),
        unit=unit.strip(),
        status=status,
    )
    session.add(goal)
    session.flush()
    return goal


def get_user_health_records(session: Session, user_id: int) -> list[HealthRecord]:
    stmt = (
        select(HealthRecord)
        .where(HealthRecord.user_id == user_id)
        .order_by(HealthRecord.record_date.desc(), HealthRecord.id.desc())
    )
    return list(session.scalars(stmt))


def get_user_timeline_events(session: Session, user_id: int, limit: int = 30) -> list[TimelineEvent]:
    stmt = (
        select(TimelineEvent)
        .where(TimelineEvent.user_id == user_id)
        .order_by(TimelineEvent.event_date.desc(), TimelineEvent.id.desc())
        .limit(limit)
    )
    return list(session.scalars(stmt))


def save_confirmed_health_record(
    session: Session,
    user_id: int,
    *,
    source_filename: str,
    file_type: str,
    record_date: date,
    raw_text_excerpt: str,
    biomarker_items: list[dict[str, Any]],
    is_demo: bool = False,
) -> HealthRecord:
    """Persist a validated health record and its user-confirmed biomarkers."""
    record = HealthRecord(
        user_id=user_id,
        source_filename=source_filename,
        file_type=file_type,
        record_date=record_date,
        raw_text_excerpt=raw_text_excerpt[:2000] if raw_text_excerpt else "",
        status="confirmed",
        is_demo=is_demo,
    )
    session.add(record)
    session.flush()

    for item in biomarker_items:
        bm = Biomarker(
            user_id=user_id,
            health_record_id=record.id,
            name=item["name"],
            canonical_name=item["canonical_name"],
            value=float(item["value"]),
            unit=item["unit"],
            original_value=float(item.get("original_value", item["value"])),
            original_unit=item.get("original_unit", item["unit"]),
            ref_low=item.get("ref_low"),
            ref_high=item.get("ref_high"),
            ref_text=item.get("ref_text"),
            measured_at=item.get("measured_at", record_date),
            organ_system=item["organ_system"],
            source=source_filename,
            confidence=float(item.get("confidence", 1.0)),
            confirmed=True,
            is_demo=is_demo,
        )
        session.add(bm)

    event = TimelineEvent(
        user_id=user_id,
        event_date=record_date,
        event_type="lab_upload",
        title=f"Uploaded {source_filename}",
        description=f"Saved {len(biomarker_items)} confirmed biomarker measurement(s).",
        organ_system=None,
        is_demo=is_demo,
    )
    session.add(event)
    session.flush()
    return record


def save_agent_insight(
    session: Session,
    user_id: int,
    *,
    question: str,
    agents_invoked: list[str],
    summary: str,
    structured_payload: dict[str, Any],
    uncertainty_note: str,
    safety_disclaimer: str,
    evidence_items: list[dict[str, str]] | None = None,
) -> AgentInsight:
    insight = AgentInsight(
        user_id=user_id,
        question=question,
        agents_invoked=agents_invoked,
        summary=summary,
        structured_payload=structured_payload,
        uncertainty_note=uncertainty_note,
        safety_disclaimer=safety_disclaimer,
    )
    session.add(insight)
    session.flush()

    for ev in evidence_items or []:
        session.add(
            EvidenceSource(
                insight_id=insight.id,
                title=ev.get("title", "General Wellness Reference"),
                source_type=ev.get("source_type", "guidance"),
                url_or_ref=ev.get("url_or_ref", "Internal Knowledge Base"),
                evidence_level=ev.get("evidence_level", "Educational"),
            )
        )
    session.flush()
    return insight


def get_user_agent_insights(session: Session, user_id: int, limit: int = 20) -> list[AgentInsight]:
    stmt = (
        select(AgentInsight)
        .where(AgentInsight.user_id == user_id)
        .order_by(AgentInsight.created_at.desc(), AgentInsight.id.desc())
        .limit(limit)
    )
    return list(session.scalars(stmt))


def get_user_consents(session: Session, user_id: int) -> list[ConsentRecord]:
    stmt = (
        select(ConsentRecord)
        .where(ConsentRecord.user_id == user_id)
        .order_by(ConsentRecord.timestamp.desc(), ConsentRecord.id.desc())
    )
    return list(session.scalars(stmt))


def export_user_data_json(session: Session, user_id: int) -> str:
    """Export all data belonging to user_id as a portable JSON bundle."""
    user = get_user_by_id(session, user_id)
    if user is None:
        raise ValueError("User not found.")
    profile = get_user_profile(session, user_id)
    biomarkers = get_user_biomarkers(session, user_id, confirmed_only=False)
    wearables = get_user_wearables(session, user_id, limit=1000)
    records = get_user_health_records(session, user_id)
    goals = get_user_goals(session, user_id)
    consents = get_user_consents(session, user_id)
    events = get_user_timeline_events(session, user_id, limit=500)

    bundle = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "user": {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "is_demo": user.is_demo,
            "created_at": user.created_at.isoformat(),
        },
        "profile": {
            "full_name": profile.full_name,
            "age": profile.age,
            "biological_sex": profile.biological_sex,
            "height_cm": profile.height_cm,
            "weight_kg": profile.weight_kg,
            "activity_level": profile.activity_level,
        }
        if profile
        else None,
        "consents": [
            {
                "consent_type": c.consent_type,
                "accepted": c.accepted,
                "version": c.version,
                "timestamp": c.timestamp.isoformat(),
            }
            for c in consents
        ],
        "health_records": [
            {
                "id": r.id,
                "source_filename": r.source_filename,
                "file_type": r.file_type,
                "record_date": r.record_date.isoformat(),
                "status": r.status,
                "is_demo": r.is_demo,
            }
            for r in records
        ],
        "biomarkers": [
            {
                "name": b.name,
                "canonical_name": b.canonical_name,
                "value": b.value,
                "unit": b.unit,
                "original_value": b.original_value,
                "original_unit": b.original_unit,
                "ref_low": b.ref_low,
                "ref_high": b.ref_high,
                "ref_text": b.ref_text,
                "measured_at": b.measured_at.isoformat(),
                "organ_system": b.organ_system,
                "source": b.source,
                "is_demo": b.is_demo,
            }
            for b in biomarkers
        ],
        "wearable_metrics": [
            {
                "recorded_date": w.recorded_date.isoformat(),
                "resting_hr": w.resting_hr,
                "hrv_ms": w.hrv_ms,
                "sleep_hours": w.sleep_hours,
                "steps": w.steps,
                "hydration_liters": w.hydration_liters,
                "active_minutes": w.active_minutes,
                "is_demo": w.is_demo,
            }
            for w in wearables
        ],
        "wellness_goals": [
            {
                "title": g.title,
                "category": g.category,
                "target_value": g.target_value,
                "current_value": g.current_value,
                "unit": g.unit,
                "status": g.status,
            }
            for g in goals
        ],
        "timeline_events": [
            {
                "event_date": e.event_date.isoformat(),
                "event_type": e.event_type,
                "title": e.title,
                "description": e.description,
                "organ_system": e.organ_system,
            }
            for e in events
        ],
    }
    return json.dumps(bundle, indent=2)


def delete_user_health_data(session: Session, user_id: int) -> None:
    """Delete all health records, biomarkers, wearables, insights, goals, and timeline events for user_id."""
    session.execute(delete(Biomarker).where(Biomarker.user_id == user_id))
    session.execute(delete(HealthRecord).where(HealthRecord.user_id == user_id))
    session.execute(delete(WearableMetric).where(WearableMetric.user_id == user_id))
    session.execute(delete(AgentInsight).where(AgentInsight.user_id == user_id))
    session.execute(delete(WellnessGoal).where(WellnessGoal.user_id == user_id))
    session.execute(delete(TimelineEvent).where(TimelineEvent.user_id == user_id))
    session.flush()


def delete_user_account(session: Session, user_id: int) -> None:
    """Permanently delete a user and all cascaded records."""
    user = get_user_by_id(session, user_id)
    if user is not None:
        session.delete(user)
        session.flush()
