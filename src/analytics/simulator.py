"""Illustrative What-If Wellness Scenario Simulator (non-diagnostic, hypothetical)."""

from __future__ import annotations

from dataclasses import dataclass


HYPOTHETICAL_NOTICE = (
    "HYPOTHETICAL / ILLUSTRATIVE SIMULATION: These scenario indices are educational "
    "lifestyle projections only. They do NOT predict diseases or guarantee biological outcomes."
)


@dataclass
class ScenarioInput:
    sleep_hours: float
    daily_steps: int
    exercise_days_per_week: int
    hydration_liters: float


@dataclass
class ScenarioResult:
    label: str
    recovery_index: float
    activity_index: float
    hydration_index: float
    overall_wellness_index: float
    qualitative_note: str


def evaluate_wellness_scenario(label: str, params: ScenarioInput) -> ScenarioResult:
    """Compute bounded 0-100 illustrative wellness habit indices."""
    # Sleep score peaks around 7.5 - 8.5 hours
    sleep_diff = abs(params.sleep_hours - 8.0)
    recovery_index = max(20.0, min(100.0, round(100.0 - sleep_diff * 18.0, 1)))

    # Activity score combines daily steps (target ~9000) and weekly exercise days (target ~4-5)
    step_score = min(100.0, (params.daily_steps / 9500.0) * 100.0)
    ex_score = min(100.0, (params.exercise_days_per_week / 5.0) * 100.0)
    activity_index = round(0.6 * step_score + 0.4 * ex_score, 1)

    # Hydration score targets ~2.5 L/day
    hydration_index = max(15.0, min(100.0, round((params.hydration_liters / 2.5) * 100.0, 1)))

    overall = round(0.35 * recovery_index + 0.40 * activity_index + 0.25 * hydration_index, 1)

    if overall >= 82:
        note = "Balanced hypothetical habit profile across sleep, movement, and hydration."
    elif overall >= 62:
        note = "Moderate hypothetical profile; small gains in sleep or daily movement could raise balance."
    else:
        note = "Lower hypothetical habit alignment; gradual, sustainable adjustments are recommended."

    return ScenarioResult(
        label=label,
        recovery_index=recovery_index,
        activity_index=activity_index,
        hydration_index=hydration_index,
        overall_wellness_index=overall,
        qualitative_note=note,
    )
