"""Page 7: Privacy Center (Consent, Export, Deletion, Security Controls)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.agents.gemini_client import is_gemini_configured
from src.auth.security import record_consent
from src.config import CONSENT_VERSION, NON_DIAGNOSTIC_DISCLAIMER
from src.database.engine import get_db_session
from src.database.repository import (
    delete_user_account,
    delete_user_health_data,
    export_user_data_json,
    get_user_by_id,
    get_user_consents,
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
    user = get_user_by_id(session, user_id)
    consents = get_user_consents(session, user_id)
    is_demo = bool(user and user.is_demo)

render_page_header(
    "Privacy Center",
    "Manage explicit consent records, export your portable health data, or delete records permanently.",
    badge_text="Security & Governance",
)
render_demo_banner(is_demo)

col_sec, col_exp = st.columns(2, gap="large")

with col_sec:
    st.subheader("Security & Isolation Status")
    render_info_card(
        "User-Scoped Access Control",
        "All database queries are strictly isolated by your authenticated user ID. "
        "Passwords are salted and hashed with PBKDF2-HMAC-SHA256 (200,000 iterations).<br/><br/>"
        f"<b>Gemini API Secret:</b> {'Configured (server-side)' if is_gemini_configured() else 'Not configured'}<br/>"
        f"<b>Consent Version:</b> {CONSENT_VERSION}",
        badge="Active Controls",
    )

    st.subheader("Consent Audit Log")
    if consents:
        df_c = pd.DataFrame(
            [
                {
                    "Consent Type": c.consent_type,
                    "Accepted": c.accepted,
                    "Version": c.version,
                    "Timestamp": c.timestamp.strftime("%Y-%m-%d %H:%M UTC"),
                }
                for c in consents
            ]
        )
        st.dataframe(df_c, use_container_width=True, hide_index=True)

with col_exp:
    st.subheader("Data Export (Portable JSON)")
    st.write("Download a complete JSON archive of your profile, consents, lab records, biomarkers, and wearables.")
    with get_db_session() as session:
        export_json = export_user_data_json(session, user_id)
    st.download_button(
        label="Download My Health Data (JSON)",
        data=export_json,
        file_name=f"biotwin_export_user_{user_id}.json",
        mime="application/json",
        type="primary",
        use_container_width=True,
    )

    st.markdown("---")
    st.subheader("Data & Account Deletion")
    st.caption(NON_DIAGNOSTIC_DISCLAIMER)

    confirm_clear = st.checkbox("I confirm I want to delete all my stored health records and biomarkers.")
    if st.button("Delete My Health Data", disabled=not confirm_clear, use_container_width=True):
        with get_db_session() as session:
            delete_user_health_data(session, user_id)
        st.success("All health records, biomarkers, wearables, and AI insights for your account were deleted.")
        st.rerun()

    if not is_demo:
        confirm_acct = st.checkbox("I confirm I want to permanently delete my entire account.")
        if st.button("Permanently Delete Account", disabled=not confirm_acct, use_container_width=True):
            with get_db_session() as session:
                delete_user_account(session, user_id)
            st.session_state.pop("biotwin_user_id", None)
            st.success("Account permanently deleted.")
            st.rerun()
    else:
        st.caption("Demo account deletion is disabled so the shared DEMO DATA remains available.")

    st.markdown("---")
    if st.button("Withdraw Health Data Processing Consent", use_container_width=True):
        with get_db_session() as session:
            record_consent(session, user_id, "health_data_processing", False)
        st.warning("Consent withdrawn. You will be prompted to re-consent before continuing.")
        st.rerun()

render_safety_footer()
