"""File upload, date, and biomarker value validation."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from src.config import MAX_UPLOAD_BYTES

ALLOWED_EXTENSIONS = {"pdf", "csv"}

# Physiologically plausible bounds for sanity checking (not diagnostic thresholds)
PLAUSIBLE_BOUNDS: dict[str, tuple[float, float]] = {
    "glucose": (20.0, 900.0),          # mg/dL
    "total_cholesterol": (40.0, 700.0),# mg/dL
    "hdl": (5.0, 200.0),               # mg/dL
    "ldl": (5.0, 500.0),               # mg/dL
    "triglycerides": (15.0, 2500.0),   # mg/dL
    "creatinine": (0.1, 25.0),         # mg/dL
    "alt": (1.0, 3000.0),              # U/L
    "ast": (1.0, 3000.0),              # U/L
    "hemoglobin": (3.0, 25.0),         # g/dL
}


def validate_uploaded_file(filename: str, content_bytes: bytes) -> tuple[bool, str, str]:
    """Validate uploaded file extension, size, and basic magic bytes.

    Returns (is_valid, file_type, error_message).
    """
    if not filename or "." not in filename:
        return False, "", "Filename must include a .pdf or .csv extension."

    ext = filename.rsplit(".", 1)[-1].strip().lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, ext, f"Unsupported file type '.{ext}'. Only PDF and CSV files are supported."

    if not content_bytes:
        return False, ext, "Uploaded file is empty."

    if len(content_bytes) > MAX_UPLOAD_BYTES:
        mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        return False, ext, f"File exceeds maximum allowed size of {mb} MB."

    if ext == "pdf" and not content_bytes.lstrip().startswith(b"%PDF"):
        return False, ext, "File has a .pdf extension but does not appear to be a valid PDF document."

    if ext == "csv":
        try:
            content_bytes[:4096].decode("utf-8")
        except UnicodeDecodeError:
            try:
                content_bytes[:4096].decode("latin-1")
            except UnicodeDecodeError:
                return False, ext, "CSV file could not be decoded as text."

    return True, ext, ""


def parse_and_validate_date(raw_date: Optional[str], fallback: Optional[date] = None) -> tuple[date, bool]:
    """Parse common date formats; return (parsed_date, is_uncertain)."""
    if not raw_date or not str(raw_date).strip():
        return (fallback or date.today()), True

    text = str(raw_date).strip()
    formats = (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%b %d, %Y",
        "%B %d, %Y",
        "%d %b %Y",
    )
    for fmt in formats:
        try:
            parsed = datetime.strptime(text, fmt).date()
            if date(1950, 1, 1) <= parsed <= date.today():
                return parsed, False
            return (fallback or date.today()), True
        except ValueError:
            continue
    return (fallback or date.today()), True


def validate_biomarker_value(canonical_name: str, value: float) -> tuple[bool, str]:
    """Check whether a normalized biomarker value is finite and within plausible bounds."""
    if value is None or value != value:  # NaN check
        return False, "Value is missing or NaN."
    if value <= 0:
        return False, "Biomarker value must be positive."
    bounds = PLAUSIBLE_BOUNDS.get(canonical_name)
    if bounds:
        low, high = bounds
        if value < low or value > high:
            return False, f"Value {value} is outside plausible range ({low}-{high}); please verify."
    return True, ""
