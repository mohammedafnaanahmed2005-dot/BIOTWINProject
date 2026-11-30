"""Biomarker unit normalization and canonical metadata."""

from __future__ import annotations

from typing import Optional

# Canonical biomarker definitions:
# canonical_name -> (display_name, standard_unit, organ_system)
CANONICAL_BIOMARKERS: dict[str, tuple[str, str, str]] = {
    "glucose": ("Glucose", "mg/dL", "Stomach"),
    "total_cholesterol": ("Total Cholesterol", "mg/dL", "Heart"),
    "hdl": ("HDL Cholesterol", "mg/dL", "Heart"),
    "ldl": ("LDL Cholesterol", "mg/dL", "Heart"),
    "triglycerides": ("Triglycerides", "mg/dL", "Liver"),
    "creatinine": ("Creatinine", "mg/dL", "Kidneys"),
    "alt": ("ALT", "U/L", "Liver"),
    "ast": ("AST", "U/L", "Liver"),
    "hemoglobin": ("Hemoglobin", "g/dL", "Lungs"),
}

ALIASES: dict[str, str] = {
    "glucose": "glucose",
    "fasting glucose": "glucose",
    "blood glucose": "glucose",
    "serum glucose": "glucose",
    "total cholesterol": "total_cholesterol",
    "cholesterol, total": "total_cholesterol",
    "cholesterol total": "total_cholesterol",
    "cholesterol": "total_cholesterol",
    "hdl": "hdl",
    "hdl cholesterol": "hdl",
    "hdl-c": "hdl",
    "ldl": "ldl",
    "ldl cholesterol": "ldl",
    "ldl-c": "ldl",
    "triglycerides": "triglycerides",
    "tg": "triglycerides",
    "creatinine": "creatinine",
    "serum creatinine": "creatinine",
    "alt": "alt",
    "sgpt": "alt",
    "alanine aminotransferase": "alt",
    "ast": "ast",
    "sgot": "ast",
    "aspartate aminotransferase": "ast",
    "hemoglobin": "hemoglobin",
    "haemoglobin": "hemoglobin",
    "hgb": "hemoglobin",
    "hb": "hemoglobin",
}


def resolve_canonical_name(raw_name: str) -> Optional[str]:
    """Map a raw lab test label to a supported canonical biomarker key."""
    if not raw_name:
        return None
    cleaned = raw_name.strip().lower().replace("_", " ")
    if cleaned in ALIASES:
        return ALIASES[cleaned]
    for alias, canonical in ALIASES.items():
        if alias in cleaned:
            return canonical
    return None


def normalize_unit(
    canonical_name: str, value: float, raw_unit: Optional[str]
) -> tuple[float, str, bool]:
    """Normalize a biomarker measurement to its canonical unit.

    Returns (normalized_value, normalized_unit, unit_was_uncertain).
    """
    _, target_unit, _ = CANONICAL_BIOMARKERS[canonical_name]
    if not raw_unit or not str(raw_unit).strip():
        return round(float(value), 3), target_unit, True

    u = str(raw_unit).strip().lower().replace(" ", "")

    if u in {"mg/dl", "mg/100ml"} and target_unit == "mg/dL":
        return round(float(value), 2), "mg/dL", False

    if u in {"u/l", "iu/l"} and target_unit == "U/L":
        return round(float(value), 2), "U/L", False

    if u in {"g/dl", "gm/dl"} and target_unit == "g/dL":
        return round(float(value), 2), "g/dL", False

    # Common SI -> US conversions
    if canonical_name == "glucose" and u in {"mmol/l"}:
        return round(float(value) * 18.0182, 2), "mg/dL", False

    if canonical_name in {"total_cholesterol", "hdl", "ldl"} and u in {"mmol/l"}:
        return round(float(value) * 38.67, 2), "mg/dL", False

    if canonical_name == "triglycerides" and u in {"mmol/l"}:
        return round(float(value) * 88.57, 2), "mg/dL", False

    if canonical_name == "creatinine" and u in {"umol/l", "µmol/l", "mcmol/l"}:
        return round(float(value) / 88.4, 2), "mg/dL", False

    if canonical_name == "hemoglobin" and u in {"g/l"}:
        return round(float(value) / 10.0, 2), "g/dL", False

    # Unknown or mismatched unit: preserve value, flag as uncertain
    return round(float(value), 3), target_unit, True
