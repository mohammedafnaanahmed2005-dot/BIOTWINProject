"""Page 4: AI Health Agents (Gemini Multi-Agent Orchestrator)."""

from __future__ import annotations

import streamlit as st

from src.agents.gemini_client import is_gemini_configured
from src.agents.orchestrator import ask_biotwin_agents
from src.agents.specialized import AGENT_NAMES
from src.database.engine import get_db_session
from src.database.repository import get_user_agent_insights, get_user_biomarkers
from src.ui.components import (
    init_and_ensure_auth,
    render_demo_banner,
    render_page_header,
    render_safety_footer,
)

user_id, _ = init_and_ensure_auth(render_sidebar=False)

with get_db_session() as session:
    all_bm = get_user_biomarkers(session, user_id)
    past_insights = get_user_agent_insights(session, user_id, limit=5)
    is_demo = any(b.is_demo for b in all_bm)

render_page_header(
    "AI Health Agents",
    "Multi-agent preventive wellness reasoning over your read-only structured health records.",
    badge_text="7 Specialized Agents",
)
render_demo_banner(is_demo)

if is_gemini_configured():
    st.success("Gemini AI Engine: Connected via server-side secrets.")
else:
    st.info(
        "Gemini API key (`GEMINI_API_KEY`) is not configured. Running in **deterministic "
        "local wellness mode** so you can still test all 7 agent roles safely."
    )

with st.expander("Active Agent Architecture (Read-Only Access)"):
    st.write(", ".join(AGENT_NAMES))
    st.caption(
        "Agents receive read-only summaries of your confirmed records, validate structured "
        "Pydantic outputs, and cannot overwrite stored measurements."
    )

if "agent_chat_history" not in st.session_state:
    st.session_state["agent_chat_history"] = []

# Quick starter prompts
st.caption("Try a question:")
q_cols = st.columns(3)
starter_prompts = [
    "How have my cholesterol and glucose trends changed over time?",
    "What do my sleep and HRV metrics suggest for recovery habits?",
    "Which wellness habits support my liver and kidney markers?",
]
clicked_prompt = None
for idx, p_text in enumerate(starter_prompts):
    with q_cols[idx]:
        if st.button(p_text, key=f"starter_q_{idx}", use_container_width=True):
            clicked_prompt = p_text

user_prompt = st.chat_input("Ask BioTwin AI Agents about your wellness records...")
active_question = clicked_prompt or user_prompt

if active_question:
    st.session_state["agent_chat_history"].append({"role": "user", "content": active_question})
    with st.spinner("Orchestrating specialized BioTwin agents..."):
        with get_db_session() as session:
            result = ask_biotwin_agents(session, user_id, active_question)
    st.session_state["agent_chat_history"].append(
        {"role": "assistant", "response": result.model_dump()}
    )

for msg in st.session_state["agent_chat_history"]:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.write(msg["content"])
    else:
        res = msg["response"]
        with st.chat_message("assistant"):
            st.markdown(res["executive_summary"])
            st.caption(f"Agents invoked: {', '.join(res['agents_invoked'])}")
            st.warning(f"**Uncertainty Notice:** {res['uncertainty_summary']}")
            if res["safety_review"].get("risk_flags"):
                for rf in res["safety_review"]["risk_flags"]:
                    st.error(rf)

            with st.expander("Inspect Individual Agent Outputs & Evidence"):
                for ao in res["agent_outputs"]:
                    st.markdown(f"**{ao['agent_name']}** (Confidence: {ao['confidence']:.0%})")
                    for obs in ao["key_observations"]:
                        st.markdown(f"- {obs}")
                    st.write(ao["interpretation"])
                    st.caption(f"Uncertainty: {ao['uncertainty_note']}")
                    st.markdown("---")
                st.markdown("**Evidence & Educational References:**")
                for ev in res["evidence_sources"]:
                    st.markdown(f"- [{ev['title']}]({ev['url_or_ref']}) — _{ev['evidence_level']}_")

if not st.session_state["agent_chat_history"] and past_insights:
    st.subheader("Recent Saved Insights")
    for ins in past_insights[:3]:
        with st.expander(f"{ins.created_at.strftime('%Y-%m-%d %H:%M')} — {ins.question}"):
            st.write(ins.summary)
            st.caption(f"Uncertainty: {ins.uncertainty_note}")

render_safety_footer()
