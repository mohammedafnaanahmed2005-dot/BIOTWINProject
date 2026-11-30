"""Page 5: Healthspan Analytics & Illustrative What-If Simulator."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics.simulator import (
    HYPOTHETICAL_NOTICE,
    ScenarioInput,
    evaluate_wellness_scenario,
)
from src.database.engine import get_db_session
from src.database.repository import get_user_biomarkers, get_user_wearables
from src.ui.components import (
    init_and_ensure_auth,
    render_demo_banner,
    render_page_header,
    render_safety_footer,
)

user_id, _ = init_and_ensure_auth(render_sidebar=False)

with get_db_session() as session:
    biomarkers = get_user_biomarkers(session, user_id, confirmed_only=True)
    wearables = get_user_wearables(session, user_id, limit=90)
    is_demo = any(b.is_demo for b in biomarkers) or any(w.is_demo for w in wearables)

render_page_header(
    "Healthspan Analytics",
    "Longitudinal biomarker & wearable analytics paired with an illustrative What-If habit simulator.",
    badge_text="Analytics & Simulation",
)
render_demo_banner(is_demo)

tab_long, tab_sim = st.tabs(["Longitudinal Trends", "What-If Wellness Simulator"])

with tab_long:
    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        st.subheader("Biomarker Trajectory")
        if biomarkers:
            df_bm = pd.DataFrame(
                [
                    {
                        "Date": b.measured_at,
                        "Biomarker": b.name,
                        "Value": b.value,
                        "Unit": b.unit,
                        "Organ": b.organ_system,
                    }
                    for b in sorted(biomarkers, key=lambda x: x.measured_at)
                ]
            )
            selected_markers = st.multiselect(
                "Filter Biomarkers",
                sorted(df_bm["Biomarker"].unique()),
                default=sorted(df_bm["Biomarker"].unique())[:3],
            )
            if selected_markers:
                sub = df_bm[df_bm["Biomarker"].isin(selected_markers)]
                fig_bm = px.line(
                    sub,
                    x="Date",
                    y="Value",
                    color="Biomarker",
                    markers=True,
                    title="Longitudinal Lab Trends",
                )
                fig_bm.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(255,255,255,0.92)",
                    font_color="#0F172A",
                    xaxis=dict(gridcolor="#E2E8F0"),
                    yaxis=dict(gridcolor="#E2E8F0"),
                )
                st.plotly_chart(fig_bm, use_container_width=True)
        else:
            st.info("Upload lab records to view longitudinal biomarker trends.")

    with col_b:
        st.subheader("Wearable Recovery & Activity")
        if wearables:
            df_w = pd.DataFrame(
                [
                    {
                        "Date": w.recorded_date,
                        "Sleep (hrs)": w.sleep_hours,
                        "HRV (ms)": w.hrv_ms,
                        "Resting HR": w.resting_hr,
                        "Steps": w.steps,
                        "Hydration (L)": w.hydration_liters,
                    }
                    for w in sorted(wearables, key=lambda x: x.recorded_date)
                ]
            )
            metric_choice = st.selectbox(
                "Wearable Metric",
                ["Sleep (hrs)", "HRV (ms)", "Resting HR", "Steps", "Hydration (L)"],
            )
            fig_w = px.area(
                df_w,
                x="Date",
                y=metric_choice,
                title=f"30-Day {metric_choice}",
            )
            fig_w.update_traces(line_color="#0284C7")
            fig_w.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(255,255,255,0.92)",
                font_color="#0F172A",
                xaxis=dict(gridcolor="#E2E8F0"),
                yaxis=dict(gridcolor="#E2E8F0"),
            )
            st.plotly_chart(fig_w, use_container_width=True)
        else:
            st.info("No wearable telemetry recorded yet.")

with tab_sim:
    st.warning(f"🧪 **{HYPOTHETICAL_NOTICE}**")

    # Baseline from user's recent wearables if available
    base_sleep = (
        round(sum(w.sleep_hours for w in wearables if w.sleep_hours) / len(wearables), 1)
        if wearables
        else 7.0
    )
    base_steps = (
        round(sum(w.steps for w in wearables if w.steps) / len(wearables))
        if wearables
        else 7000
    )
    base_hyd = (
        round(sum(w.hydration_liters for w in wearables if w.hydration_liters) / len(wearables), 1)
        if wearables
        else 2.0
    )

    c1, c2 = st.columns([1, 1.3], gap="large")
    with c1:
        st.subheader("Adjust Hypothetical Habits")
        sim_sleep = st.slider("Target Sleep Duration (hours/night)", 4.5, 10.0, float(base_sleep), 0.25)
        sim_steps = st.slider("Daily Step Goal", 2000, 16000, int(base_steps), 500)
        sim_ex = st.slider("Structured Exercise Frequency (days/week)", 0, 7, 4, 1)
        sim_hyd = st.slider("Daily Hydration Habit (L/day)", 0.8, 4.0, float(base_hyd), 0.1)

    baseline_res = evaluate_wellness_scenario(
        "Current Baseline (Illustrative)",
        ScenarioInput(
            sleep_hours=float(base_sleep),
            daily_steps=int(base_steps),
            exercise_days_per_week=3,
            hydration_liters=float(base_hyd),
        ),
    )
    target_res = evaluate_wellness_scenario(
        "What-If Scenario (Hypothetical)",
        ScenarioInput(
            sleep_hours=float(sim_sleep),
            daily_steps=int(sim_steps),
            exercise_days_per_week=int(sim_ex),
            hydration_liters=float(sim_hyd),
        ),
    )

    with c2:
        st.subheader("Hypothetical Scenario Comparison")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Overall Index", f"{target_res.overall_wellness_index}", f"{target_res.overall_wellness_index - baseline_res.overall_wellness_index:+.1f}")
        m2.metric("Recovery", f"{target_res.recovery_index}", f"{target_res.recovery_index - baseline_res.recovery_index:+.1f}")
        m3.metric("Activity", f"{target_res.activity_index}", f"{target_res.activity_index - baseline_res.activity_index:+.1f}")
        m4.metric("Hydration", f"{target_res.hydration_index}", f"{target_res.hydration_index - baseline_res.hydration_index:+.1f}")

        categories = ["Recovery", "Activity", "Hydration", "Overall"]
        fig_comp = go.Figure(
            data=[
                go.Bar(
                    name=baseline_res.label,
                    x=categories,
                    y=[
                        baseline_res.recovery_index,
                        baseline_res.activity_index,
                        baseline_res.hydration_index,
                        baseline_res.overall_wellness_index,
                    ],
                    marker_color="#475569",
                ),
                go.Bar(
                    name=target_res.label,
                    x=categories,
                    y=[
                        target_res.recovery_index,
                        target_res.activity_index,
                        target_res.hydration_index,
                        target_res.overall_wellness_index,
                    ],
                    marker_color="#0284C7",
                ),
            ]
        )
        fig_comp.update_layout(
            barmode="group",
            yaxis=dict(range=[0, 105], title="Illustrative Index (0-100)", gridcolor="#E2E8F0"),
            xaxis=dict(gridcolor="#E2E8F0"),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.92)",
            font_color="#0F172A",
            height=320,
        )
        st.plotly_chart(fig_comp, use_container_width=True)
        st.info(target_res.qualitative_note)

render_safety_footer()
