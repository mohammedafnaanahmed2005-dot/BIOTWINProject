"""BioTwin AI — Main Streamlit entry point with native multipage navigation."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="BioTwin AI — Biological Digital Twin",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.ui.components import init_and_ensure_auth

with st.sidebar:
    st.markdown(
        """
        <div style="padding:0.2rem 0 0.6rem 0;">
            <span style="font-size:1.35rem; font-weight:700; color:#00E5FF;">🧬 BioTwin AI</span><br/>
            <span style="font-size:0.78rem; color:#94A3B8;">Preventive Wellness Digital Twin</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

# Enforce authentication and explicit consent across all pages
init_and_ensure_auth()

pages = [
    st.Page("pages/1_BioTwin_Dashboard.py", title="BioTwin Dashboard", icon="📊", default=True),
    st.Page("pages/2_3D_Digital_Twin.py", title="3D Digital Twin", icon="🧬"),
    st.Page("pages/3_Health_Records.py", title="Health Records", icon="📄"),
    st.Page("pages/4_AI_Health_Agents.py", title="AI Health Agents", icon="🤖"),
    st.Page("pages/5_Healthspan_Analytics.py", title="Healthspan Analytics", icon="📈"),
    st.Page("pages/6_BioTwin_Time_Machine.py", title="BioTwin Time Machine", icon="⏳"),
    st.Page("pages/7_Privacy_Center.py", title="Privacy Center", icon="🔒"),
]

nav = st.navigation(pages)
nav.run()
