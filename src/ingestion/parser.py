"""PDF (PyMuPDF) and CSV biomarker extraction pipeline."""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import date
from typing import Optional

import pymupdf

from src.ingestion.normalizer import CANONICAL_BIOMARKERS, normalize_unit, resolve_canonical_name
from src.ingestion.validator import parse_and_validate_date, validate_biomarker_value


@dataclass
class ExtractedMeasurement:
    """Structured candidate biomarker extracted from a PDF or CSV file."""

    name: str
    canonical_name: str
    value: float
    unit: str
    original_value: float
    original_unit: str
    ref_low: Optional[float]
    ref_high: Optional[float]
    ref_text: Optional[str]
    measured_at: date
    organ_system: str
    source: str
    confidence: float
    uncertain: bool
    uncertainty_reason: str


_DATE_IN_TEXT_RE = re.compile(
    r"(?:date|collected|reported|sample date)?\s*[:\-]?\s*"
    r"(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})",
    re.IGNORECASE,
)

# Matches e.g.: "Glucose 96 mg/dL (70 - 99)" or "ALT: 28 U/L [7-56]" or "LDL Cholesterol 112 mg/dL < 100"
_LINE_BIOMARKER_RE = re.compile(
    r"(?P<label>[A-Za-z][A-Za-z0-9\s,\-]{1,35}?)\s*[:\-]?\s+"
    r"(?P<value>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>mg/dL|mmol/L|umol/L|µmol/L|U/L|IU/L|g/dL|g/L|gm/dL)?\s*"
    r"(?:\((?P<ref_paren>[^)]+)\)|\[(?P<ref_bracket>[^\]]+)\]|(?P<ref_cmp>[<>]=?\s*\d+(?:\.\d+)?))?",
    re.IGNORECASE,
)


def _parse_reference_range(ref_str: Optional[str]) -> tuple[Optional[float], Optional[float], Optional[str]]:
    """Extract numeric ref_low/ref_high only when explicitly present; never invent missing ranges."""
    if not ref_str or not str(ref_str).strip():
        return None, None, None
    cleaned = str(ref_str).strip()

    range_match = re.search(r"(\d+(?:\.\d+)?)\s*[-–to]+\s*(\d+(?:\.\d+)?)", cleaned, re.IGNORECASE)
    if range_match:
        return float(range_match.group(1)), float(range_match.group(2)), cleaned

    lt_match = re.search(r"<\s*=?\s*(\d+(?:\.\d+)?)", cleaned)
    if lt_match:
        return 0.0, float(lt_match.group(1)), cleaned

    gt_match = re.search(r">\s*=?\s*(\d+(?:\.\d+)?)", cleaned)
    if gt_match:
        return float(gt_match.group(1)), None, cleaned

    return None, None, cleaned


def extract_text_from_pdf(content_bytes: bytes) -> str:
    """Extract plain text from a PDF using PyMuPDF (fitz)."""
    doc = pymupdf.open(stream=content_bytes, filetype="pdf")
    try:
        pages_text = [page.get_text("text") for page in doc]
        return "\n".join(pages_text).strip()
    finally:
        doc.close()


def parse_pdf_measurements(
    content_bytes: bytes,
    source_filename: str,
    fallback_date: Optional[date] = None,
) -> tuple[str, date, list[ExtractedMeasurement]]:
    """Extract text and candidate biomarker measurements from a PDF lab report."""
    text = extract_text_from_pdf(content_bytes)

    doc_date = fallback_date or date.today()
    date_uncertain = True
    date_match = _DATE_IN_TEXT_RE.search(text)
    if date_match:
        doc_date, date_uncertain = parse_and_validate_date(date_match.group(1), fallback=doc_date)

    results: list[ExtractedMeasurement] = []
    seen_canonical: set[str] = set()

    for line in text.splitlines():
        line_clean = line.strip()
        if not line_clean:
            continue
        match = _LINE_BIOMARKER_RE.search(line_clean)
        if not match:
            continue

        raw_label = match.group("label").strip()
        canonical = resolve_canonical_name(raw_label)
        if not canonical or canonical in seen_canonical:
            continue

        raw_val = float(match.group("value"))
        raw_unit = match.group("unit") or ""
        norm_val, norm_unit, unit_uncertain = normalize_unit(canonical, raw_val, raw_unit)
        val_ok, val_msg = validate_biomarker_value(canonical, norm_val)

        ref_raw = match.group("ref_paren") or match.group("ref_bracket") or match.group("ref_cmp")
        ref_low, ref_high, ref_text = _parse_reference_range(ref_raw)

        reasons: list[str] = []
        if date_uncertain:
            reasons.append("Date not clearly found in PDF; defaulted.")
        if unit_uncertain:
            reasons.append("Unit missing or non-standard; please confirm.")
        if not val_ok:
            reasons.append(val_msg)

        uncertain = bool(reasons)
        confidence = 0.95 if not uncertain else (0.65 if val_ok else 0.4)
        display_name, _, organ_system = CANONICAL_BIOMARKERS[canonical]

        seen_canonical.add(canonical)
        results.append(
            ExtractedMeasurement(
                name=display_name,
                canonical_name=canonical,
                value=norm_val,
                unit=norm_unit,
                original_value=raw_val,
                original_unit=raw_unit or norm_unit,
                ref_low=ref_low,
                ref_high=ref_high,
                ref_text=ref_text,
                measured_at=doc_date,
                organ_system=organ_system,
                source=source_filename,
                confidence=confidence,
                uncertain=uncertain,
                uncertainty_reason=" ".join(reasons),
            )
        )

    return text, doc_date, results


def parse_csv_measurements(
    content_bytes: bytes,
    source_filename: str,
    fallback_date: Optional[date] = None,
) -> tuple[str, date, list[ExtractedMeasurement]]:
    """Parse structured biomarker measurements from a CSV file."""
    try:
        text = content_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return text, (fallback_date or date.today()), []

    # Flexible column name mapping
    lower_cols = {c.strip().lower(): c for c in reader.fieldnames if c}

    def _pick(row: dict, *candidates: str) -> Optional[str]:
        for cand in candidates:
            if cand in lower_cols:
                val = row.get(lower_cols[cand])
                if val is not None and str(val).strip() != "":
                    return str(val).strip()
        return None

    results: list[ExtractedMeasurement] = []
    latest_date = fallback_date or date.today()

    for row in reader:
        raw_name = _pick(row, "biomarker", "name", "test", "test_name", "measurement", "analyte")
        raw_val_str = _pick(row, "value", "result", "measurement_value")
        if not raw_name or not raw_val_str:
            continue

        canonical = resolve_canonical_name(raw_name)
        if not canonical:
            continue

        try:
            raw_val = float(re.sub(r"[^0-9.\-]", "", raw_val_str))
        except ValueError:
            continue

        raw_unit = _pick(row, "unit", "units")
        raw_date = _pick(row, "date", "measured_at", "collected_date", "record_date")
        ref_raw = _pick(row, "reference_range", "ref_range", "reference", "range")
        ref_low_str = _pick(row, "ref_low", "low")
        ref_high_str = _pick(row, "ref_high", "high")

        parsed_date, date_uncertain = parse_and_validate_date(raw_date, fallback=latest_date)
        latest_date = parsed_date

        norm_val, norm_unit, unit_uncertain = normalize_unit(canonical, raw_val, raw_unit)
        val_ok, val_msg = validate_biomarker_value(canonical, norm_val)

        if ref_low_str or ref_high_str:
            ref_low = float(ref_low_str) if ref_low_str else None
            ref_high = float(ref_high_str) if ref_high_str else None
            ref_text = ref_raw or f"{ref_low or ''} - {ref_high or ''}".strip(" -")
        else:
            ref_low, ref_high, ref_text = _parse_reference_range(ref_raw)

        reasons: list[str] = []
        if date_uncertain:
            reasons.append("Date missing or unrecognized; defaulted.")
        if unit_uncertain:
            reasons.append("Unit missing or non-standard; please confirm.")
        if not val_ok:
            reasons.append(val_msg)

        uncertain = bool(reasons)
        confidence = 0.98 if not uncertain else (0.70 if val_ok else 0.40)
        display_name, _, organ_system = CANONICAL_BIOMARKERS[canonical]

        results.append(
            ExtractedMeasurement(
                name=display_name,
                canonical_name=canonical,
                value=norm_val,
                unit=norm_unit,
                original_value=raw_val,
                original_unit=raw_unit or norm_unit,
                ref_low=ref_low,
                ref_high=ref_high,
                ref_text=ref_text,
                measured_at=parsed_date,
                organ_system=organ_system,
                source=source_filename,
                confidence=confidence,
                uncertain=uncertain,
                uncertainty_reason=" ".join(reasons),
            )
        )

    return text, latest_date, results
