"""Modular organ & anatomical system registry for BioTwin AI."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OrganSpec:
    """Metadata, PBR material hints, and measurement mapping for an anatomical region."""

    key: str
    organ_id: str
    display_name: str
    system_group: str
    summary: str
    biomarker_keys: tuple[str, ...]
    wearable_keys: tuple[str, ...]
    wellness_focus: str
    center: tuple[float, float, float]
    radii: tuple[float, float, float]
    color: str
    roughness: float = 0.42
    metalness: float = 0.04
    paired: bool = False
    pair_offset_x: float = 0.0


ORGAN_REGISTRY: dict[str, OrganSpec] = {
    "Brain": OrganSpec(
        key="Brain",
        organ_id="organ_brain",
        display_name="Brain & Nervous System",
        system_group="Nervous",
        summary=(
            "Represents cognitive recovery, sleep architecture, and autonomic balance "
            "tracked through wearable sleep and HRV trends."
        ),
        biomarker_keys=(),
        wearable_keys=("sleep_hours", "hrv_ms"),
        wellness_focus="Consistent 7-9h sleep, stress recovery, and circadian regularity.",
        center=(0.0, 0.02, 1.66),
        radii=(0.11, 0.13, 0.10),
        color="#D8A7A7",
        roughness=0.38,
    ),
    "Heart": OrganSpec(
        key="Heart",
        organ_id="organ_heart",
        display_name="Heart & Cardiovascular",
        system_group="Cardiovascular",
        summary=(
            "Maps lipid panel markers (Total Cholesterol, HDL, LDL) alongside resting "
            "heart rate and heart rate variability."
        ),
        biomarker_keys=("total_cholesterol", "hdl", "ldl"),
        wearable_keys=("resting_hr", "hrv_ms"),
        wellness_focus="Aerobic Zone-2 conditioning, balanced dietary fats, and recovery.",
        center=(0.05, 0.06, 1.18),
        radii=(0.08, 0.08, 0.09),
        color="#9E2A3B",
        roughness=0.28,
    ),
    "Lungs": OrganSpec(
        key="Lungs",
        organ_id="organ_lungs",
        display_name="Lungs & Respiratory System",
        system_group="Respiratory",
        summary=(
            "Connects oxygen-carrying hemoglobin measurements with cardiorespiratory "
            "activity minutes."
        ),
        biomarker_keys=("hemoglobin",),
        wearable_keys=("active_minutes",),
        wellness_focus="Cardiorespiratory endurance, breathwork, and clean air exposure.",
        center=(0.0, 0.02, 1.22),
        radii=(0.10, 0.10, 0.16),
        color="#C97A7E",
        roughness=0.48,
        paired=True,
        pair_offset_x=0.14,
    ),
    "Liver": OrganSpec(
        key="Liver",
        organ_id="organ_liver",
        display_name="Liver & Lipid Metabolism",
        system_group="Hepatic",
        summary=(
            "Maps hepatic enzyme markers (ALT, AST) and triglycerides to reflect "
            "metabolic processing and nutrition habits."
        ),
        biomarker_keys=("alt", "ast", "triglycerides"),
        wearable_keys=(),
        wellness_focus="Whole-food nutrition, moderated refined sugars, and regular movement.",
        center=(-0.10, 0.05, 0.98),
        radii=(0.12, 0.09, 0.08),
        color="#7A2E2B",
        roughness=0.26,
    ),
    "Stomach": OrganSpec(
        key="Stomach",
        organ_id="organ_stomach",
        display_name="Stomach & Glycemic Balance",
        system_group="Digestive",
        summary=(
            "Maps fasting/serum glucose trends with meal timing and post-meal activity "
            "patterns."
        ),
        biomarker_keys=("glucose",),
        wearable_keys=("steps",),
        wellness_focus="Fiber-rich meals, post-meal walking, and steady glycemic habits.",
        center=(0.08, 0.06, 0.95),
        radii=(0.09, 0.08, 0.08),
        color="#C87570",
        roughness=0.36,
    ),
    "Kidneys": OrganSpec(
        key="Kidneys",
        organ_id="organ_kidneys",
        display_name="Kidneys & Renal System",
        system_group="Renal",
        summary=(
            "Maps serum creatinine with daily hydration logs to support fluid and "
            "electrolyte wellness tracking."
        ),
        biomarker_keys=("creatinine",),
        wearable_keys=("hydration_liters",),
        wellness_focus="Steady daily hydration and balanced mineral intake.",
        center=(0.0, -0.06, 0.92),
        radii=(0.055, 0.045, 0.07),
        color="#8B3238",
        roughness=0.30,
        paired=True,
        pair_offset_x=0.11,
    ),
    "Intestines": OrganSpec(
        key="Intestines",
        organ_id="organ_intestines",
        display_name="Intestines & Gut Microbiome",
        system_group="Digestive",
        summary=(
            "Represents digestive transit, hydration balance, and fiber-supported "
            "metabolic wellness."
        ),
        biomarker_keys=("glucose",),
        wearable_keys=("hydration_liters", "steps"),
        wellness_focus="Diverse plant fiber, fermented foods, and consistent hydration.",
        center=(0.0, 0.04, 0.78),
        radii=(0.14, 0.09, 0.12),
        color="#D4958A",
        roughness=0.40,
    ),
    "Skeleton": OrganSpec(
        key="Skeleton",
        organ_id="system_skeleton",
        display_name="Skeletal System",
        system_group="Structural",
        summary=(
            "Anatomical bone framework supporting posture, mineral density, and "
            "joint alignment."
        ),
        biomarker_keys=(),
        wearable_keys=("steps", "active_minutes"),
        wellness_focus="Weight-bearing movement, resistance training, and posture mobility.",
        center=(0.0, 0.0, 0.95),
        radii=(0.20, 0.12, 0.55),
        color="#E2DAC8",
        roughness=0.58,
    ),
    "Muscular": OrganSpec(
        key="Muscular",
        organ_id="system_muscular",
        display_name="Muscular System",
        system_group="Structural",
        summary=(
            "Tracks daily step volume, active minutes, and physical activity goals "
            "supporting metabolic healthspan and mobility."
        ),
        biomarker_keys=(),
        wearable_keys=("steps", "active_minutes"),
        wellness_focus="Daily step cadence, progressive strength work, and recovery.",
        center=(0.0, -0.02, 0.65),
        radii=(0.18, 0.11, 0.22),
        color="#9B3B3E",
        roughness=0.45,
    ),
    "Skin": OrganSpec(
        key="Skin",
        organ_id="system_skin",
        display_name="Body Shell & Integumentary",
        system_group="Envelope",
        summary=(
            "Outer anatomical envelope providing spatial context for internal organs "
            "across Realistic, X-Ray, and Holographic modes."
        ),
        biomarker_keys=(),
        wearable_keys=("hydration_liters",),
        wellness_focus="Hydration, UV protection, and restorative sleep.",
        center=(0.0, 0.0, 0.90),
        radii=(0.28, 0.16, 0.85),
        color="#38BDF8",
        roughness=0.55,
    ),
}


def list_organ_keys() -> list[str]:
    """Return ordered list of supported organ and anatomical system keys."""
    return list(ORGAN_REGISTRY.keys())


def get_organ_spec(organ_key: str) -> OrganSpec:
    """Return OrganSpec for a key, defaulting to Heart if unknown."""
    return ORGAN_REGISTRY.get(organ_key, ORGAN_REGISTRY["Heart"])
