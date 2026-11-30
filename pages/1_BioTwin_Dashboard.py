"""Page 1: BioTwin Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.agents.gemini_client import is_gemini_configured
from src.database.engine import get_db_session
from src.database.repository import (
    get_latest_biomarkers_by_name,
    get_user_agent_insights,
    get_user_biomarkers,
    get_user_goals,
    get_user_profile,
    get_user_timeline_events,
    get_user_wearables,
    update_user_profile,
)
from src.ui.components import (
    init_and_ensure_auth,
    render_demo_banner,
    render_info_card,
    render_page_header,
    render_safety_footer,
)

user_id, _ = init_and_ensure_auth(render_sidebar=False)

with get_db_session() as session:
    profile = get_user_profile(session, user_id)
    latest_bm = get_latest_biomarkers_by_name(session, user_id)
    all_bm = get_user_biomarkers(session, user_id)
    wearables = get_user_wearables(session, user_id, limit=30)
    goals = get_user_goals(session, user_id)
    insights = get_user_agent_insights(session, user_id, limit=3)
    events = get_user_timeline_events(session, user_id, limit=8)
    is_demo = any(b.is_demo for b in all_bm) or (profile and "DEMO" in profile.full_name)

render_page_header(
    "BioTwin Dashboard",
    "Unified overview of your biological profile, recent measurements, wellness goals, and AI explanations.",
    badge_text="DEMO DATA" if is_demo else "Personal Twin",
)
render_demo_banner(bool(is_demo))

# Top KPI Row
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Confirmed Biomarkers", len(latest_bm), help="Distinct validated lab analytes")
with col2:
    avg_sleep = (
        round(sum(w.sleep_hours for w in wearables if w.sleep_hours) / max(1, len(wearables)), 1)
        if wearables
        else "—"
    )
    st.metric("Avg Sleep (30d)", f"{avg_sleep} hrs" if avg_sleep != "—" else "—")
with col3:
    avg_steps = (
        f"{round(sum(w.steps for w in wearables if w.steps) / max(1, len(wearables))):,}"
        if wearables
        else "—"
    )
    st.metric("Avg Daily Steps", avg_steps)
with col4:
    avg_hrv = (
        round(sum(w.hrv_ms for w in wearables if w.hrv_ms) / max(1, len(wearables)), 1)
        if wearables
        else "—"
    )
    st.metric("Avg HRV", f"{avg_hrv} ms" if avg_hrv != "—" else "—")

st.markdown("---")

# User Profile + Wellness Goals
left_col, right_col = st.columns([1.05, 1.35], gap="large")

with left_col:
    st.subheader("User Profile")
    if profile:
        bmi = round(profile.weight_kg / ((profile.height_cm / 100.0) ** 2), 1)
        render_info_card(
            profile.full_name,
            f"Age: <b>{profile.age}</b> &nbsp;|&nbsp; Sex: <b>{profile.biological_sex}</b><br/>"
            f"Height: <b>{profile.height_cm} cm</b> &nbsp;|&nbsp; Weight: <b>{profile.weight_kg} kg</b> "
            f"(BMI: {bmi})<br/>Activity Level: <b>{profile.activity_level}</b>",
            badge="Profile",
        )
        with st.expander("Edit Profile"):
            with st.form("edit_profile_form"):
                p_name = st.text_input("Full Name", value=profile.full_name)
                p_age = st.number_input("Age", min_value=13, max_value=120, value=int(profile.age))
                p_sex = st.selectbox(
                    "Biological Sex",
                    ["Not specified", "Female", "Male", "Other"],
                    index=["Not specified", "Female", "Male", "Other"].index(profile.biological_sex)
                    if profile.biological_sex in ["Not specified", "Female", "Male", "Other"]
                    else 0,
                )
                p_h = st.number_input("Height (cm)", min_value=80.0, max_value=250.0, value=float(profile.height_cm))
                p_w = st.number_input("Weight (kg)", min_value=25.0, max_value=350.0, value=float(profile.weight_kg))
                p_act = st.selectbox(
                    "Activity Level",
                    ["Sedentary", "Light", "Moderate", "Active", "Athlete"],
                    index=["Sedentary", "Light", "Moderate", "Active", "Athlete"].index(profile.activity_level)
                    if profile.activity_level in ["Sedentary", "Light", "Moderate", "Active", "Athlete"]
                    else 2,
                )
                if st.form_submit_button("Save Profile", use_container_width=True):
                    with get_db_session() as s2:
                        update_user_profile(
                            s2,
                            user_id,
                            full_name=p_name,
                            age=int(p_age),
                            biological_sex=p_sex,
                            height_cm=float(p_h),
                            weight_kg=float(p_w),
                            activity_level=p_act,
                        )
                    st.success("Profile updated.")
                    st.rerun()

    st.subheader("Wellness Goals")
    if goals:
        for g in goals:
            pct = min(1.0, max(0.0, g.current_value / g.target_value)) if g.target_value > 0 else 0.0
            st.write(f"**{g.title}** ({g.current_value} / {g.target_value} {g.unit})")
            st.progress(pct)
    else:
        st.caption("No wellness goals configured yet.")

with right_col:
    st.subheader("Recent Measurements & Historical Chart")
    if latest_bm:
        bm_rows = [
            {
                "Biomarker": b.name,
                "Value": f"{b.value} {b.unit}",
                "Reference": b.ref_text or "Not provided",
                "Organ": b.organ_system,
                "Date": b.measured_at.isoformat(),
            }
            for b in latest_bm.values()
        ]
        st.dataframe(pd.DataFrame(bm_rows), use_container_width=True, hide_index=True)

        # Historical chart for selected biomarker
        available_names = sorted({b.name for b in all_bm})
        chosen = st.selectbox("Select Biomarker Trend", available_names, index=0)
        hist = sorted([b for b in all_bm if b.name == chosen], key=lambda x: x.measured_at)
        if hist:
            df_hist = pd.DataFrame(
                [
                    {"Date": h.measured_at, "Value": h.value, "Unit": h.unit}
                    for h in hist
                ]
            )
            fig = px.line(
                df_hist,
                x="Date",
                y="Value",
                markers=True,
                title=f"{chosen} ({hist[0].unit}) Over Time",
            )
            fig.update_traces(line_color="#0284C7", marker=dict(size=9, color="#0D9488"))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(255,255,255,0.92)",
                font_color="#0F172A",
                height=300,
                xaxis=dict(gridcolor="#E2E8F0"),
                yaxis=dict(gridcolor="#E2E8F0"),
            )
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No lab measurements yet. Upload a PDF or CSV on the Health Records page.")

st.markdown("---")
col_ai, col_act = st.columns([1.2, 1.0], gap="large")

with col_ai:
    st.subheader("AI-Generated Explanations")
    if not is_gemini_configured():
        st.caption("Gemini API key not configured — deterministic wellness summaries remain active.")
    if insights:
        latest_ins = insights[0]
        render_info_card(
            f"Latest Insight: {latest_ins.question}",
            f"{latest_ins.summary}<br/><br/><span style='color:#94A3B8; font-size:0.82rem;'>"
            f"Agents: {', '.join(latest_ins.agents_invoked)}</span>",
            badge="AI Explanation",
        )
    else:
        render_info_card(
            "Ask BioTwin AI Health Agents",
            "Visit the **AI Health Agents** page to ask questions about your biomarkers, "
            "wearable trends, or preventive wellness habits.",
            badge="Ready",
        )

with col_act:
    st.subheader("Recent Activity")
    if events:
        for ev in events[:5]:
            st.markdown(f"- **{ev.event_date.isoformat()}** — {ev.title}: _{ev.description}_")
    else:
        st.caption("No timeline activity recorded yet.")

render_safety_footer()
