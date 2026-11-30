"""Tests for PDF (PyMuPDF) and CSV ingestion, unit normalization, and validation."""

from __future__ import annotations

import pymupdf

from src.ingestion.normalizer import normalize_unit
from src.ingestion.parser import parse_csv_measurements, parse_pdf_measurements
from src.ingestion.validator import validate_biomarker_value, validate_uploaded_file


def test_file_validation():
    ok, ftype, _ = validate_uploaded_file("lab.csv", b"biomarker,value,unit\nGlucose,95,mg/dL\n")
    assert ok and ftype == "csv"

    ok_bad_ext, _, msg = validate_uploaded_file("malware.exe", b"MZ...")
    assert not ok_bad_ext
    assert "Unsupported file type" in msg

    ok_fake_pdf, _, msg_pdf = validate_uploaded_file("fake.pdf", b"not a pdf")
    assert not ok_fake_pdf
    assert "valid PDF" in msg_pdf


def test_unit_normalization_and_bounds():
    val, unit, unc = normalize_unit("glucose", 5.5, "mmol/L")
    assert unit == "mg/dL"
    assert not unc
    assert 98.0 <= val <= 100.0

    val_cr, unit_cr, unc_cr = normalize_unit("creatinine", 88.4, "umol/L")
    assert unit_cr == "mg/dL"
    assert not unc_cr
    assert val_cr == 1.0

    ok, _ = validate_biomarker_value("glucose", 95.0)
    assert ok
    ok_bad, _ = validate_biomarker_value("glucose", -5.0)
    assert not ok_bad


def test_csv_parsing_preserves_missing_reference_ranges():
    csv_bytes = (
        "biomarker,value,unit,date,reference_range\n"
        "Glucose,94,mg/dL,2026-08-12,70 - 99\n"
        "ALT,26,U/L,2026-08-12,\n"
    ).encode("utf-8")
    _text, doc_date, items = parse_csv_measurements(csv_bytes, "panel.csv")
    assert doc_date.isoformat() == "2026-08-12"
    assert len(items) == 2
    assert items[0].ref_low == 70.0 and items[0].ref_high == 99.0
    # Never invent missing reference ranges
    assert items[1].ref_low is None and items[1].ref_high is None and items[1].ref_text is None


def test_pdf_extraction_with_pymupdf():
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (50, 72),
        "BioTwin Synthetic Lab Report\n"
        "Date: 2026-09-10\n"
        "Glucose: 91 mg/dL (70 - 99)\n"
        "Total Cholesterol: 188 mg/dL (< 200)\n"
        "Hemoglobin: 14.9 g/dL (13.5 - 17.5)\n",
    )
    pdf_bytes = doc.tobytes()
    doc.close()

    text, doc_date, items = parse_pdf_measurements(pdf_bytes, "report.pdf")
    assert "Glucose" in text
    assert doc_date.isoformat() == "2026-09-10"
    names = {i.canonical_name for i in items}
    assert {"glucose", "total_cholesterol", "hemoglobin"}.issubset(names)
