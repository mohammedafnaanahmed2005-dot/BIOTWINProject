"""Page 3: Health Records (PDF & CSV Upload, Extraction, Confirmation, Storage)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.database.engine import get_db_session
from src.database.repository import (
    get_user_biomarkers,
    get_user_health_records,
    save_confirmed_health_record,
)
from src.ingestion.normalizer import CANONICAL_BIOMARKERS
from src.ingestion.parser import parse_csv_measurements, parse_pdf_measurements
from src.ingestion.validator import validate_biomarker_value, validate_uploaded_file
from src.ui.components import (
    init_and_ensure_auth,
    render_demo_banner,
    render_page_header,
    render_safety_footer,
)

user_id, _ = init_and_ensure_auth(render_sidebar=False)

with get_db_session() as session:
    records = get_user_health_records(session, user_id)
    biomarkers = get_user_biomarkers(session, user_id, confirmed_only=True)
    is_demo = any(r.is_demo for r in records)

render_page_header(
    "Health Records",
    "Upload PDF lab reports (PyMuPDF) or structured CSV files, verify uncertain extractions, and save confirmed records.",
    badge_text="Ingestion Pipeline",
)
render_demo_banner(is_demo)

st.markdown(
    "**Supported Biomarkers:** "
    + ", ".join(v[0] for v in CANONICAL_BIOMARKERS.values())
)

uploaded = st.file_uploader(
    "Upload Lab Report (PDF or CSV, max 10 MB)",
    type=["pdf", "csv"],
    accept_multiple_files=False,
)

if uploaded is not None:
    content_bytes = uploaded.getvalue()
    is_valid, file_type, err_msg = validate_uploaded_file(uploaded.name, content_bytes)
    if not is_valid:
        st.error(err_msg)
    else:
        if file_type == "pdf":
            raw_text, doc_date, extracted = parse_pdf_measurements(content_bytes, uploaded.name)
        else:
            raw_text, doc_date, extracted = parse_csv_measurements(content_bytes, uploaded.name)

        st.success(f"Validated `{uploaded.name}` ({file_type.upper()}). Extracted {len(extracted)} measurement(s).")

        with st.expander("View Extracted Raw Text Excerpt"):
            st.text(raw_text[:1500] if raw_text else "(No text extracted)")

        if not extracted:
            st.warning(
                "No supported biomarkers were automatically matched. Ensure the file contains "
                "supported test names and numeric values."
            )
        else:
            st.subheader("Confirm Extracted Measurements")
            st.caption(
                "Review any flagged items (uncertain date, missing unit, or out-of-bounds value). "
                "Reference ranges are preserved as found and never invented."
            )
            editable_rows = []
            for item in extracted:
                editable_rows.append(
                    {
                        "Confirm": True,
                        "Biomarker": item.name,
                        "canonical_name": item.canonical_name,
                        "Value": item.value,
                        "Unit": item.unit,
                        "Original Value": item.original_value,
                        "Original Unit": item.original_unit,
                        "Ref Low": item.ref_low,
                        "Ref High": item.ref_high,
                        "Ref Text": item.ref_text or "",
                        "Date": item.measured_at.isoformat(),
                        "Organ": item.organ_system,
                        "Uncertain": item.uncertain,
                        "Notes": item.uncertainty_reason or "OK",
                    }
                )

            edited_df = st.data_editor(
                pd.DataFrame(editable_rows),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "canonical_name": None,
                    "Confirm": st.column_config.CheckboxColumn("Save?", default=True),
                    "Value": st.column_config.NumberColumn("Normalized Value", min_value=0.01),
                    "Uncertain": st.column_config.CheckboxColumn("Flagged", disabled=True),
                },
            )

            if st.button("Save Confirmed Measurements", type="primary"):
                to_save = []
                validation_errors = []
                for _, row in edited_df.iterrows():
                    if not bool(row["Confirm"]):
                        continue
                    cname = str(row["canonical_name"])
                    val = float(row["Value"])
                    ok, msg = validate_biomarker_value(cname, val)
                    if not ok:
                        validation_errors.append(f"{row['Biomarker']}: {msg}")
                        continue
                    to_save.append(
                        {
                            "name": str(row["Biomarker"]),
                            "canonical_name": cname,
                            "value": val,
                            "unit": str(row["Unit"]),
                            "original_value": float(row["Original Value"]),
                            "original_unit": str(row["Original Unit"]),
                            "ref_low": None if pd.isna(row["Ref Low"]) else float(row["Ref Low"]),
                            "ref_high": None if pd.isna(row["Ref High"]) else float(row["Ref High"]),
                            "ref_text": str(row["Ref Text"]).strip() or None,
                            "measured_at": pd.to_datetime(row["Date"]).date(),
                            "organ_system": str(row["Organ"]),
                            "confidence": 0.9 if not bool(row["Uncertain"]) else 0.8,
                        }
                    )

                if validation_errors:
                    for verr in validation_errors:
                        st.error(verr)
                elif not to_save:
                    st.warning("No measurements selected to save.")
                else:
                    with get_db_session() as session:
                        save_confirmed_health_record(
                            session,
                            user_id,
                            source_filename=uploaded.name,
                            file_type=file_type,
                            record_date=doc_date,
                            raw_text_excerpt=raw_text[:1500],
                            biomarker_items=to_save,
                        )
                    st.success(f"Saved {len(to_save)} confirmed measurement(s) to your account.")
                    st.rerun()

st.markdown("---")
tab_rec, tab_bm = st.tabs(["Uploaded Records", "Confirmed Biomarkers"])

with tab_rec:
    if records:
        df_r = pd.DataFrame(
            [
                {
                    "Filename": r.source_filename,
                    "Type": r.file_type.upper(),
                    "Record Date": r.record_date.isoformat(),
                    "Status": r.status,
                    "Demo": "DEMO DATA" if r.is_demo else "User Upload",
                }
                for r in records
            ]
        )
        st.dataframe(df_r, use_container_width=True, hide_index=True)
    else:
        st.caption("No uploaded records yet.")

with tab_bm:
    if biomarkers:
        df_b = pd.DataFrame(
            [
                {
                    "Date": b.measured_at.isoformat(),
                    "Biomarker": b.name,
                    "Value": b.value,
                    "Unit": b.unit,
                    "Original": f"{b.original_value} {b.original_unit}",
                    "Reference Range": b.ref_text or "Not provided",
                    "Organ": b.organ_system,
                    "Source": b.source,
                }
                for b in biomarkers
            ]
        )
        st.dataframe(df_b, use_container_width=True, hide_index=True)
    else:
        st.caption("No confirmed biomarkers stored yet.")

render_safety_footer()
