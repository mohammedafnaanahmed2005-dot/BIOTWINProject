"""Multi-agent orchestrator for BioTwin AI."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from src.agents.schemas import OrchestratedResponse
from src.agents.specialized import (
    build_verified_evidence_sources,
    run_safety_review,
    run_specialized_agent,
    select_relevant_agents,
)
from src.database.repository import (
    get_latest_biomarkers_by_name,
    get_user_biomarkers,
    get_user_profile,
    get_user_wearables,
    save_agent_insight,
)


def _build_read_only_context(session: Session, user_id: int) -> tuple[str, dict[str, Any]]:
    """Retrieve read-only structured health context for a specific user."""
    profile = get_user_profile(session, user_id)
    latest_map = get_latest_biomarkers_by_name(session, user_id)
    all_biomarkers = get_user_biomarkers(session, user_id, confirmed_only=True)
    wearables = get_user_wearables(session, user_id, limit=14)

    profile_dict = (
        {
            "full_name": profile.full_name,
            "age": profile.age,
            "biological_sex": profile.biological_sex,
            "height_cm": profile.height_cm,
            "weight_kg": profile.weight_kg,
            "activity_level": profile.activity_level,
        }
        if profile
        else {}
    )

    latest_list = [
        {
            "name": b.name,
            "canonical_name": b.canonical_name,
            "value": b.value,
            "unit": b.unit,
            "ref_text": b.ref_text,
            "measured_at": b.measured_at.isoformat(),
            "organ_system": b.organ_system,
            "is_demo": b.is_demo,
        }
        for b in latest_map.values()
    ]

    # Compute simple earliest vs latest trends
    by_name: dict[str, list] = {}
    for b in all_biomarkers:
        by_name.setdefault(b.canonical_name, []).append(b)

    trends = []
    for cname, items in by_name.items():
        if len(items) >= 2:
            ordered = sorted(items, key=lambda x: x.measured_at)
            earliest, latest = ordered[0], ordered[-1]
            trends.append(
                {
                    "name": latest.name,
                    "earliest": earliest.value,
                    "latest": latest.value,
                    "unit": latest.unit,
                    "delta": round(latest.value - earliest.value, 2),
                }
            )

    wearable_summary = {}
    if wearables:
        sleeps = [w.sleep_hours for w in wearables if w.sleep_hours is not None]
        steps = [w.steps for w in wearables if w.steps is not None]
        hrs = [w.resting_hr for w in wearables if w.resting_hr is not None]
        hrvs = [w.hrv_ms for w in wearables if w.hrv_ms is not None]
        wearable_summary = {
            "days_count": len(wearables),
            "avg_sleep_hours": round(sum(sleeps) / len(sleeps), 2) if sleeps else None,
            "avg_steps": round(sum(steps) / len(steps)) if steps else None,
            "avg_resting_hr": round(sum(hrs) / len(hrs), 1) if hrs else None,
            "avg_hrv_ms": round(sum(hrvs) / len(hrvs), 1) if hrvs else None,
        }

    ctx = {
        "profile": profile_dict,
        "latest_biomarkers": latest_list,
        "biomarker_trends": trends,
        "wearable_summary": wearable_summary,
    }
    return json.dumps(ctx, indent=2), ctx


def ask_biotwin_agents(session: Session, user_id: int, question: str) -> OrchestratedResponse:
    """Orchestrate multi-agent reasoning over read-only user health records."""
    clean_question = question.strip()
    if not clean_question:
        raise ValueError("Question cannot be empty.")

    context_summary, structured_ctx = _build_read_only_context(session, user_id)
    agents_to_run = select_relevant_agents(clean_question)

    outputs = []
    used_live_gemini = False
    for agent_name in agents_to_run:
        out, live = run_specialized_agent(agent_name, clean_question, context_summary, structured_ctx)
        outputs.append(out)
        used_live_gemini = used_live_gemini or live

    safety_review = run_safety_review(clean_question, outputs)
    evidence_sources = build_verified_evidence_sources()

    # Compose executive summary from agent interpretations
    coach_out = next((o for o in outputs if o.agent_name == "Wellness Coach Agent"), outputs[-1])
    bio_out = next((o for o in outputs if o.agent_name == "Biomarker Agent"), None)

    summary_parts = []
    if bio_out:
        summary_parts.append(bio_out.interpretation)
    summary_parts.append(coach_out.interpretation)
    if safety_review.risk_flags:
        summary_parts.insert(0, " ".join(safety_review.risk_flags))

    executive_summary = " ".join(summary_parts)
    uncertainty_summary = (
        "Interpretations are based solely on your stored wellness records and general preventive "
        "health principles. Lab values can fluctuate with fasting, hydration, and timing."
    )
    if not used_live_gemini:
        uncertainty_summary += (
            " (Running in local deterministic mode because GEMINI_API_KEY is not configured.)"
        )

    actionable_steps = [
        "Maintain consistent sleep and wake times (aiming for 7-9 hours).",
        "Include light post-meal movement such as a 10-15 minute walk.",
        "Review any out-of-range or uncertain lab values with a qualified clinician.",
    ]

    result = OrchestratedResponse(
        question=clean_question,
        agents_invoked=agents_to_run,
        executive_summary=executive_summary,
        agent_outputs=outputs,
        actionable_wellness_steps=actionable_steps,
        evidence_sources=evidence_sources,
        uncertainty_summary=uncertainty_summary,
        safety_review=safety_review,
        used_live_gemini=used_live_gemini,
    )

    save_agent_insight(
        session,
        user_id,
        question=clean_question,
        agents_invoked=agents_to_run,
        summary=executive_summary,
        structured_payload=result.model_dump(),
        uncertainty_note=uncertainty_summary,
        safety_disclaimer=safety_review.safety_disclaimer,
        evidence_items=[e.model_dump() for e in evidence_sources],
    )

    return result
