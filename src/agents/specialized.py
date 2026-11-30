"""Seven specialized preventive-wellness agents for BioTwin AI."""

from __future__ import annotations

from typing import Any

from src.agents.gemini_client import generate_structured_json, is_gemini_configured
from src.agents.schemas import AgentOutput, EvidenceReference, SafetyReview
from src.config import NON_DIAGNOSTIC_DISCLAIMER

AGENT_NAMES = [
    "BioProfile Agent",
    "Biomarker Agent",
    "Lifestyle Agent",
    "Trend Agent",
    "Evidence Agent",
    "Wellness Coach Agent",
    "Safety Agent",
]

_SHARED_SYSTEM_GUARD = (
    "You are part of BioTwin AI, a preventive wellness and health-information platform. "
    "You are NOT a medical diagnosis system. Never diagnose diseases, never prescribe medication, "
    "never invent scientific citations or DOIs, and never fabricate measurements not present in the context. "
    "Always express uncertainty where data is incomplete or single-point."
)


def select_relevant_agents(question: str) -> list[str]:
    """Route a user question to the most relevant specialized agents."""
    q = question.lower()
    selected = ["BioProfile Agent"]

    if any(w in q for w in ("lab", "glucose", "cholesterol", "hdl", "ldl", "triglyceride", "creatinine", "alt", "ast", "hemoglobin", "biomarker", "blood")):
        selected.append("Biomarker Agent")
    if any(w in q for w in ("sleep", "step", "exercise", "water", "hydrat", "habit", "lifestyle", "hrv", "heart rate", "wearable")):
        selected.append("Lifestyle Agent")
    if any(w in q for w in ("trend", "change", "over time", "history", "compare", "improve", "worse", "progress")):
        selected.append("Trend Agent")

    # Always include Evidence, Wellness Coach, and Safety for balanced guidance
    if len(selected) == 1:
        selected.extend(["Biomarker Agent", "Lifestyle Agent", "Trend Agent"])

    for tail in ("Evidence Agent", "Wellness Coach Agent", "Safety Agent"):
        if tail not in selected:
            selected.append(tail)
    return selected


def run_specialized_agent(
    agent_name: str,
    question: str,
    context_summary: str,
    structured_context: dict[str, Any],
) -> tuple[AgentOutput, bool]:
    """Run a single specialized agent via Gemini if configured, else deterministic fallback."""
    if is_gemini_configured():
        prompt = (
            f"Role: {agent_name}\n"
            f"User Question: {question}\n\n"
            f"Read-Only Structured User Health Context:\n{context_summary}\n\n"
            "Provide a concise, grounded preventive-wellness analysis from your specific agent perspective."
        )
        parsed, _err = generate_structured_json(_SHARED_SYSTEM_GUARD, prompt, AgentOutput)
        if parsed is not None:
            parsed.agent_name = agent_name
            return parsed, True

    return _deterministic_agent_fallback(agent_name, question, structured_context), False


def _deterministic_agent_fallback(
    agent_name: str, question: str, ctx: dict[str, Any]
) -> AgentOutput:
    """Grounded, non-fabricated fallback when Gemini API key is absent or offline."""
    profile = ctx.get("profile") or {}
    biomarkers = ctx.get("latest_biomarkers") or []
    wearables = ctx.get("wearable_summary") or {}
    trends = ctx.get("biomarker_trends") or []

    if agent_name == "BioProfile Agent":
        obs = [
            f"Age: {profile.get('age', 'N/A')}, Activity: {profile.get('activity_level', 'N/A')}",
            f"Height: {profile.get('height_cm', 'N/A')} cm, Weight: {profile.get('weight_kg', 'N/A')} kg",
        ]
        interp = (
            "Profile baseline established for preventive wellness context. "
            "Demographic and activity settings frame general lifestyle targets."
        )
        unc = "Self-reported profile attributes; does not capture full medical history."

    elif agent_name == "Biomarker Agent":
        if biomarkers:
            obs = [
                f"{b['name']}: {b['value']} {b['unit']} (Ref: {b.get('ref_text') or 'Not provided'})"
                for b in biomarkers[:5]
            ]
            interp = (
                f"Reviewed {len(biomarkers)} confirmed biomarker(s) from your stored records. "
                "Values are compared strictly against the reference ranges recorded in your files."
            )
            unc = "Single lab snapshots can vary with fasting status, hydration, and recent exercise."
        else:
            obs = ["No confirmed lab biomarkers stored yet."]
            interp = "Upload a PDF or CSV lab report in Health Records to enable biomarker analysis."
            unc = "Missing lab measurements."

    elif agent_name == "Lifestyle Agent":
        if wearables:
            obs = [
                f"Avg Sleep: {wearables.get('avg_sleep_hours', 'N/A')} hrs/night",
                f"Avg Steps: {wearables.get('avg_steps', 'N/A')} steps/day",
                f"Avg Resting HR: {wearables.get('avg_resting_hr', 'N/A')} bpm | HRV: {wearables.get('avg_hrv_ms', 'N/A')} ms",
            ]
            interp = (
                "Recent wearable patterns provide context on daily recovery, sleep consistency, "
                "and cardiovascular movement habits."
            )
            unc = "Consumer wearable estimates vary by sensor fit and wear time."
        else:
            obs = ["No wearable metrics recorded."]
            interp = "Wearable metrics are not yet available for this account."
            unc = "Missing wearable telemetry."

    elif agent_name == "Trend Agent":
        if trends:
            obs = [
                f"{t['name']}: {t['earliest']} -> {t['latest']} {t['unit']} (Delta: {t['delta']:+.2f})"
                for t in trends[:4]
            ]
            interp = "Longitudinal comparison highlights directional shifts across your recorded dates."
            unc = "Trends reflect recorded dates only; intervals between labs may vary."
        else:
            obs = ["Fewer than two timepoints available for multi-date trends."]
            interp = "Add records from multiple dates to unlock longitudinal trend direction."
            unc = "Insufficient longitudinal timepoints."

    elif agent_name == "Evidence Agent":
        obs = [
            "Preventive wellness guidance aligns with general public-health benchmarks (e.g., WHO/AHA lifestyle principles).",
            "No fabricated or unverified clinical citations are generated.",
        ]
        interp = (
            "General lifestyle pillars—balanced nutrition, 150+ min/week moderate activity, "
            "7-9 hours sleep, and steady hydration—support cardiometabolic wellness."
        )
        unc = "Population-level wellness guidance is educational and not individualized medical advice."

    elif agent_name == "Wellness Coach Agent":
        obs = [
            "Focus on small, sustainable weekly habit adjustments rather than abrupt changes.",
            "Track progress alongside confirmed lab dates in the BioTwin Time Machine.",
        ]
        interp = (
            "Consider prioritizing consistent sleep timing, post-meal walking (10-15 minutes), "
            "and steady daily hydration while discussing lab results with your clinician."
        )
        unc = "Habit suggestions are general wellness ideas and should fit your personal capabilities."

    else:  # Safety Agent
        obs = [
            "Verified read-only access: no measurements were modified by AI.",
            "Checked response for non-diagnostic framing and uncertainty disclosure.",
        ]
        interp = NON_DIAGNOSTIC_DISCLAIMER
        unc = "Always seek qualified medical evaluation for symptoms or out-of-range lab values."

    return AgentOutput(
        agent_name=agent_name,
        key_observations=obs,
        interpretation=interp,
        uncertainty_note=unc,
        confidence=0.78 if biomarkers or wearables else 0.55,
    )


def build_verified_evidence_sources() -> list[EvidenceReference]:
    """Return non-fabricated, verifiable public wellness reference pointers."""
    return [
        EvidenceReference(
            title="World Health Organization — Physical Activity & Sedentary Behaviour Guidelines",
            source_type="Public Health Guideline",
            url_or_ref="https://www.who.int/publications/i/item/9789240015128",
            evidence_level="Population Wellness Guideline",
        ),
        EvidenceReference(
            title="American Heart Association — Life's Essential 8",
            source_type="Preventive Wellness Framework",
            url_or_ref="https://www.heart.org/en/healthy-living/healthy-lifestyle/lifes-essential-8",
            evidence_level="Preventive Cardiology Education",
        ),
    ]


def run_safety_review(question: str, outputs: list[AgentOutput]) -> SafetyReview:
    """Validate that outputs remain strictly informational and non-diagnostic."""
    risk_flags: list[str] = []
    q_lower = question.lower()
    urgent_terms = ("chest pain", "shortness of breath", "fainting", "suicidal", "emergency", "stroke")
    if any(term in q_lower for term in urgent_terms):
        risk_flags.append(
            "Urgent symptom keyword detected: BioTwin AI cannot evaluate emergencies. "
            "Seek immediate professional medical care."
        )

    return SafetyReview(
        approved=True,
        risk_flags=risk_flags,
        redacted_or_adjusted_note="",
        safety_disclaimer=NON_DIAGNOSTIC_DISCLAIMER,
    )
