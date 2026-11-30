"""Reusable UI components, auth gate, and safety banners for BioTwin AI."""

from __future__ import annotations

import streamlit as st

from src.auth.security import (
    authenticate_user,
    has_required_consents,
    record_consent,
    register_user,
)
from src.config import NON_DIAGNOSTIC_DISCLAIMER
from src.database.engine import get_db_session, init_db
from src.database.repository import get_user_by_id
from src.database.seed_demo import DEMO_EMAIL, DEMO_PASSWORD, ensure_demo_user
from src.ui.theme import apply_biotwin_theme


def render_page_header(title: str, subtitle: str, badge_text: str | None = None) -> None:
    """Render a consistent clinical medical page header."""
    badge_html = f'<span class="biotwin-badge">{badge_text}</span>' if badge_text else ""
    st.markdown(
        f"""
        <div class="biotwin-header">
            {badge_html}
            <h1 class="biotwin-title" style="margin:0.3rem 0 0 0; color:#0F172A;">{title}</h1>
            <div class="biotwin-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_demo_banner(is_demo: bool) -> None:
    """Clearly label synthetic demonstration data whenever active."""
    if is_demo:
        st.info(
            "**DEMO DATA ACTIVE** — You are exploring BioTwin AI with synthetic sample records. "
            "These numbers do not represent a real person's clinical history."
        )


def render_safety_footer() -> None:
    """Render the mandatory non-diagnostic safety notice."""
    st.divider()
    st.caption(f"🛡️ **Preventive Wellness Notice:** {NON_DIAGNOSTIC_DISCLAIMER}")


def render_info_card(title: str, body: str, badge: str | None = None) -> None:
    badge_html = f'<span class="biotwin-badge">{badge}</span><br/>' if badge else ""
    st.markdown(
        f"""
        <div class="biotwin-card">
            {badge_html}
            <div style="font-weight:600; color:#0369A1; font-size:1.02rem; margin-top:0.25rem;">{title}</div>
            <div style="color:#334155; font-size:0.92rem; margin-top:0.35rem; line-height:1.5;">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def init_and_ensure_auth(render_sidebar: bool = True) -> tuple[int, bool]:
    """Initialize DB, render sidebar session info, and enforce login + explicit consent.

    Returns (user_id, is_demo). Calls st.stop() if unauthenticated or consent pending.
    """
    apply_biotwin_theme()
    init_db()

    with get_db_session() as session:
        ensure_demo_user(session)

    user_id = st.session_state.get("biotwin_user_id")
    if user_id is not None:
        with get_db_session() as session:
            user = get_user_by_id(session, int(user_id))
            if user is None:
                st.session_state.pop("biotwin_user_id", None)
                user_id = None
            else:
                consent_ok = has_required_consents(session, user.id)
                username = user.username
                is_demo = user.is_demo

        if user_id is not None:
            if render_sidebar:
                with st.sidebar:
                    st.markdown(
                        f'<div class="biotwin-card">'
                        f'<span class="pulse-dot"></span><b>{username}</b><br/>'
                        f'<span style="font-size:0.8rem; color:#475569;">'
                        f'{"Mode: DEMO DATA" if is_demo else "Mode: Personal Account"}'
                        f'</span></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("Sign Out", use_container_width=True):
                        st.session_state.pop("biotwin_user_id", None)
                        st.rerun()

            if not consent_ok:
                _render_consent_gate(int(user_id))
                st.stop()
            return int(user_id), bool(is_demo)

    _render_auth_portal()
    st.stop()
    return 0, False  # Unreachable


def _render_consent_gate(user_id: int) -> None:
    render_page_header(
        "Explicit Wellness Consent Required",
        "Review and confirm how BioTwin AI processes your uploaded health records.",
        badge_text="Privacy & Consent",
    )
    st.warning(NON_DIAGNOSTIC_DISCLAIMER)
    c1 = st.checkbox("I understand BioTwin AI is a preventive wellness tool and NOT a medical diagnosis system.")
    c2 = st.checkbox("I consent to storing and processing my uploaded health records in my isolated account.")
    if st.button("Confirm & Continue", type="primary", disabled=not (c1 and c2)):
        with get_db_session() as session:
            record_consent(session, user_id, "wellness_platform_terms", True)
            record_consent(session, user_id, "health_data_processing", True)
        st.rerun()


def _render_auth_portal() -> None:
    render_page_header(
        "BioTwin AI",
        "Interactive 3D Biological Digital Twin & Preventive Healthspan Intelligence",
        badge_text="Hack2Skill MVP",
    )
    st.info(NON_DIAGNOSTIC_DISCLAIMER)

    col_demo, col_auth = st.columns([1, 1.35], gap="large")

    with col_demo:
        render_info_card(
            "Instant Synthetic Demo",
            "Explore the 3D Digital Twin, 4 longitudinal lab panels, 30 days of wearable telemetry, "
            "Time Machine comparisons, and AI Health Agents using clearly labelled DEMO DATA.",
            badge="DEMO DATA",
        )
        if st.button("Launch Demo Account", type="primary", use_container_width=True):
            with get_db_session() as session:
                demo_user = authenticate_user(session, DEMO_EMAIL, DEMO_PASSWORD)
                if demo_user is not None:
                    st.session_state["biotwin_user_id"] = demo_user.id
            st.rerun()

    with col_auth:
        tab_login, tab_reg = st.tabs(["Sign In", "Create Account"])
        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In", use_container_width=True)
                if submitted:
                    with get_db_session() as session:
                        user = authenticate_user(session, email, password)
                        if user is None:
                            st.error("Invalid email or password.")
                        else:
                            st.session_state["biotwin_user_id"] = user.id
                            st.rerun()

        with tab_reg:
            with st.form("register_form"):
                reg_name = st.text_input("Full Name / Username")
                reg_email = st.text_input("Email Address")
                reg_pw = st.text_input("Password (min 6 chars)", type="password")
                reg_consent = st.checkbox(
                    "I accept the preventive wellness terms (non-diagnostic) and consent to data storage."
                )
                reg_submit = st.form_submit_button("Create Account", use_container_width=True)
                if reg_submit:
                    try:
                        with get_db_session() as session:
                            user = register_user(
                                session,
                                email=reg_email,
                                username=reg_name,
                                password=reg_pw,
                                accepted_consent=reg_consent,
                            )
                            st.session_state["biotwin_user_id"] = user.id
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
