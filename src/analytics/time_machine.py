"""BioTwin Time Machine: historical two-date comparison and organ delta mapping."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from src.database.models import Biomarker


@dataclass
class ComparisonRow:
    canonical_name: str
    name: str
    organ_system: str
    unit: str
    previous_value: float
    current_value: float
    abs_diff: float
    pct_diff: Optional[float]
    ref_text: Optional[str]


def get_available_measurement_dates(biomarkers: list[Biomarker]) -> list[date]:
    """Return sorted unique measurement dates (oldest to newest)."""
    dates = sorted({b.measured_at for b in biomarkers})
    return dates


def compare_two_dates(
    biomarkers: list[Biomarker],
    previous_date: date,
    current_date: date,
) -> list[ComparisonRow]:
    """Compare confirmed biomarkers between two selected dates."""
    prev_map: dict[str, Biomarker] = {}
    curr_map: dict[str, Biomarker] = {}

    for b in biomarkers:
        if b.measured_at == previous_date:
            prev_map[b.canonical_name] = b
        elif b.measured_at == current_date:
            curr_map[b.canonical_name] = b

    rows: list[ComparisonRow] = []
    for cname, prev_b in prev_map.items():
        if cname not in curr_map:
            continue
        curr_b = curr_map[cname]
        abs_diff = round(curr_b.value - prev_b.value, 3)
        pct_diff = (
            round((abs_diff / prev_b.value) * 100.0, 2)
            if prev_b.value not in (0, 0.0)
            else None
        )
        rows.append(
            ComparisonRow(
                canonical_name=cname,
                name=curr_b.name,
                organ_system=curr_b.organ_system,
                unit=curr_b.unit,
                previous_value=prev_b.value,
                current_value=curr_b.value,
                abs_diff=abs_diff,
                pct_diff=pct_diff,
                ref_text=curr_b.ref_text or prev_b.ref_text,
            )
        )
    return sorted(rows, key=lambda r: r.name)


def summarize_organ_deltas(rows: list[ComparisonRow]) -> dict[str, list[ComparisonRow]]:
    """Group Time Machine comparison rows by organ system."""
    grouped: dict[str, list[ComparisonRow]] = {}
    for row in rows:
        grouped.setdefault(row.organ_system, []).append(row)
    return grouped
