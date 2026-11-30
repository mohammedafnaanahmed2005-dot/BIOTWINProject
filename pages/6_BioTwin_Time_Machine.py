"""Page 6: BioTwin Time Machine (Historical Two-Date Comparison & Organ Mapping)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics.time_machine import (
    compare_two_dates,
    get_available_measurement_dates,
    summarize_organ_deltas,
)
from src.database.engine import get_db_session
from src.database.repository import get_user_biomarkers
from src.twin3d.organ_registry import get_organ_spec
from src.ui.components import (
    init_and_ensure_auth,
    render_demo_banner,
    render_info_card,
    render_page_header,
    render_safety_footer,
)

user_id, _ = init_and_ensure_auth(render_sidebar=False)

with get_db_session() as session:
    biomarkers = get_user_biomarkers(session, user_id, confirmed_only=True)
    is_demo = any(b.is_demo for b in biomarkers)

render_page_header(
    "BioTwin Time Machine",
    "Compare any two recorded dates to inspect absolute and percentage shifts across organ systems.",
    badge_text="Time Travel",
)
render_demo_banner(is_demo)

dates = get_available_measurement_dates(biomarkers)

if len(dates) < 2:
    st.info(
        "At least two distinct measurement dates are required for Time Machine comparisons. "
        "Upload another dated lab report on the **Health Records** page."
    )
    render_safety_footer()
    st.stop()

col_d1, col_d2 = st.columns(2)
with col_d1:
    prev_date = st.selectbox("Previous Date (Baseline)", dates, index=0)
with col_d2:
    curr_date = st.selectbox("Current Date (Comparison)", dates, index=len(dates) - 1)

if prev_date == curr_date:
    st.warning("Select two different dates to compute meaningful deltas.")

rows = compare_two_dates(biomarkers, prev_date, curr_date)

if not rows:
    st.warning("No overlapping biomarkers were found between the two selected dates.")
else:
    st.subheader(f"Comparison: {prev_date.isoformat()} → {curr_date.isoformat()}")
    df_comp = pd.DataFrame(
        [
            {
                "Biomarker": r.name,
                "Organ System": r.organ_system,
                "Previous": f"{r.previous_value} {r.unit}",
                "Current": f"{r.current_value} {r.unit}",
                "Absolute Diff": f"{r.abs_diff:+.2f} {r.unit}",
                "% Diff": f"{r.pct_diff:+.2f}%" if r.pct_diff is not None else "N/A",
                "Reference": r.ref_text or "Not provided",
            }
            for r in rows
        ]
    )
    st.dataframe(df_comp, use_container_width=True, hide_index=True)

    # Historical chart across all dates for compared biomarkers
    compared_names = {r.canonical_name for r in rows}
    df_hist = pd.DataFrame(
        [
            {"Date": b.measured_at, "Biomarker": b.name, "Value": b.value, "Organ": b.organ_system}
            for b in sorted(biomarkers, key=lambda x: x.measured_at)
            if b.canonical_name in compared_names
        ]
    )
    fig = px.line(
        df_hist,
        x="Date",
        y="Value",
        color="Biomarker",
        markers=True,
        title="Full Historical Trajectory of Compared Biomarkers",
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.92)",
        font_color="#0F172A",
        xaxis=dict(gridcolor="#E2E8F0"),
        yaxis=dict(gridcolor="#E2E8F0"),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Organ System Panel Updates
    st.subheader("Organ System Mapping & Panel Updates")
    organ_groups = summarize_organ_deltas(rows)
    org_cols = st.columns(min(3, len(organ_groups)))
    for idx, (organ_key, organ_rows) in enumerate(organ_groups.items()):
        spec = get_organ_spec(organ_key)
        lines = "<br/>".join(
            f"<b>{r.name}</b>: {r.previous_value} → {r.current_value} {r.unit} "
            f"({r.abs_diff:+.2f}" + (f", {r.pct_diff:+.1f}%" if r.pct_diff is not None else "") + ")"
            for r in organ_rows
        )
        with org_cols[idx % len(org_cols)]:
            render_info_card(spec.display_name, lines, badge=organ_key)

render_safety_footer()
