"""Page 2: 3D Digital Twin — Cinematic Three.js WebGL Anatomy Viewer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import ORGAN_HIGHLIGHT_DISCLAIMER
from src.database.engine import get_db_session
from src.database.repository import get_user_biomarkers, get_user_wearables
from src.twin3d.component import has_anatomical_assets, render_anatomy_viewer
from src.twin3d.organ_registry import ORGAN_REGISTRY, get_organ_spec, list_organ_keys
from src.twin3d.plotly_twin import build_digital_twin_figure
from src.ui.components import (
    init_and_ensure_auth,
    render_demo_banner,
    render_info_card,
    render_page_header,
    render_safety_footer,
)

user_id, is_demo = init_and_ensure_auth(render_sidebar=False)

with get_db_session() as session:
    all_bm = get_user_biomarkers(session, user_id, confirmed_only=True)
    wearables = get_user_wearables(session, user_id, limit=30)

render_page_header(
    "3D Digital Twin",
    "Cinematic interactive anatomy with Realistic, X-Ray, and Holographic modes — organ-mapped wellness categories.",
    badge_text="WebGL Anatomy Viewer",
)
render_demo_banner(is_demo)

st.info(f"🔬 **Educational Visualization Notice:** {ORGAN_HIGHLIGHT_DISCLAIMER}")

# ── Session state ──────────────────────────────────────────────────────────────
if "twin_organ" not in st.session_state:
    st.session_state["twin_organ"] = "Heart"
if "twin_mode" not in st.session_state:
    st.session_state["twin_mode"] = "realistic"
if "twin_camera" not in st.session_state:
    st.session_state["twin_camera"] = "full_body"
if "twin_animate" not in st.session_state:
    st.session_state["twin_animate"] = True

has_3d = has_anatomical_assets()

# ── Layout: left controls | 3D viewer | right info ────────────────────────────
left_col, viewer_col, right_col = st.columns([1, 2.6, 1.3], gap="medium")

with left_col:
    st.markdown("**Render Mode**")
    mode_map = {"🫀 Realistic": "realistic", "🔵 X-Ray": "xray", "💠 Holographic": "holographic"}
    for label, val in mode_map.items():
        is_active = st.session_state["twin_mode"] == val
        btn_type = "primary" if is_active else "secondary"
        if st.button(label, key=f"mode_{val}", type=btn_type, use_container_width=True):
            st.session_state["twin_mode"] = val
            st.rerun()

    st.markdown("---")
    st.markdown("**Select Organ**")
    organ_keys = list_organ_keys()
    for ok in organ_keys:
        spec = get_organ_spec(ok)
        is_sel = st.session_state["twin_organ"] == ok
        if st.button(
            f"{'▶ ' if is_sel else ''}{ok}",
            key=f"org_btn_{ok}",
            type="primary" if is_sel else "secondary",
            use_container_width=True,
        ):
            st.session_state["twin_organ"] = ok
            st.session_state["twin_camera"] = "full_body"
            st.rerun()

    st.markdown("---")
    st.markdown("**Animations**")
    animate = st.toggle("Organ Motion", value=st.session_state["twin_animate"], key="anim_toggle")
    if animate != st.session_state["twin_animate"]:
        st.session_state["twin_animate"] = animate
        st.rerun()

    if not has_3d:
        st.warning("WebGL viewer assets missing — using Plotly 3D fallback.")

with viewer_col:
    # Camera presets bar
    cam_cols = st.columns(5)
    cam_presets = [("Front","front"),("Back","back"),("Side","side"),("Top","top"),("Full Body","full_body")]
    for i, (label, preset) in enumerate(cam_presets):
        with cam_cols[i]:
            if st.button(label, key=f"cam_{preset}", use_container_width=True):
                st.session_state["twin_camera"] = preset
                st.rerun()

    if has_3d:
        # ── Bidirectional Three.js WebGL Component ────────────────────────────
        event = render_anatomy_viewer(
            selected_organ=st.session_state["twin_organ"],
            view_mode=st.session_state["twin_mode"],
            camera_preset=st.session_state["twin_camera"],
            animate_organs=st.session_state["twin_animate"],
            body_opacity=0.88,
            height=620,
            key="biotwin_anatomy_3d",
        )
        # Sync organ selection from JS click back into session state
        if event and isinstance(event, dict) and event.get("type") == "organ_selected":
            new_organ = event.get("organ")
            if new_organ and new_organ != st.session_state["twin_organ"]:
                st.session_state["twin_organ"] = new_organ
                st.rerun()
            elif new_organ is None:
                st.session_state["twin_organ"] = "Heart"
                st.rerun()
    else:
        # ── Plotly 3D Fallback ────────────────────────────────────────────────
        fig_3d = build_digital_twin_figure(
            selected_organ=st.session_state["twin_organ"],
            camera_preset=st.session_state["twin_camera"],
        )
        selection = st.plotly_chart(
            fig_3d,
            use_container_width=True,
            on_select="rerun",
            selection_mode="points",
            key="biotwin_plotly_3d",
        )
        if selection and getattr(selection, "selection", None):
            pts = selection.selection.get("points", [])
            for pt in pts:
                cd = pt.get("customdata")
                if cd in ORGAN_REGISTRY and cd != st.session_state["twin_organ"]:
                    st.session_state["twin_organ"] = cd
                    st.rerun()

    # Attribution
    if has_3d:
        st.caption(
            "🔬 Anatomy data: [Z-Anatomy](https://www.z-anatomy.com/) (CC BY-SA 4.0) · "
            "NIH 3D/Visible Human organs ([MIT](https://github.com/code4fukui/human_organs))"
        )

with right_col:
    spec = get_organ_spec(st.session_state["twin_organ"])

    st.markdown("**Selected Organ**")
    render_info_card(
        spec.display_name,
        f"<b>System:</b> {spec.system_group}<br/><br/>{spec.summary}<br/><br/>"
        f"<span style='color:#2DD4BF;'>🌱 {spec.wellness_focus}</span>",
        badge=spec.key,
    )

    # ── Biomarker data for this organ ─────────────────────────────────────────
    organ_bms = [b for b in all_bm if b.canonical_name in spec.biomarker_keys]
    wearable_keys = spec.wearable_keys

    st.markdown("**Wellness Measurements**")
    if organ_bms:
        latest_map: dict[str, object] = {}
        for b in sorted(organ_bms, key=lambda x: x.measured_at, reverse=True):
            if b.canonical_name not in latest_map:
                latest_map[b.canonical_name] = b

        st.dataframe(
            pd.DataFrame([
                {
                    "Measurement": b.name,
                    "Value": f"{b.value} {b.unit}",
                    "Reference": b.ref_text or "Not provided",
                    "Date": b.measured_at.isoformat(),
                }
                for b in latest_map.values()
            ]),
            use_container_width=True,
            hide_index=True,
        )

        # Historical trend
        df_trend = pd.DataFrame([
            {"Date": b.measured_at, "Biomarker": b.name, "Value": b.value}
            for b in sorted(organ_bms, key=lambda x: x.measured_at)
        ])
        if len(df_trend) > 1:
            fig_t = px.line(df_trend, x="Date", y="Value", color="Biomarker", markers=True,
                            title=f"{spec.key} Trend")
            fig_t.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.92)",
                                font_color="#0F172A", height=220, showlegend=False,
                                margin=dict(l=0, r=0, t=28, b=0),
                                xaxis=dict(gridcolor="#E2E8F0"), yaxis=dict(gridcolor="#E2E8F0"))
            st.plotly_chart(fig_t, use_container_width=True)

    elif wearable_keys and wearables:
        # Wearable fallback
        wk = wearable_keys[0]
        df_w = pd.DataFrame([
            {"Date": w.recorded_date, wk: getattr(w, wk)}
            for w in sorted(wearables, key=lambda x: x.recorded_date)
            if getattr(w, wk) is not None
        ])
        if not df_w.empty:
            fig_w = px.area(df_w, x="Date", y=wk, title=f"{spec.key} · {wk}")
            fig_w.update_traces(line_color="#0D9488")
            fig_w.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.92)",
                                font_color="#0F172A", height=220, margin=dict(l=0, r=0, t=28, b=0),
                                xaxis=dict(gridcolor="#E2E8F0"), yaxis=dict(gridcolor="#E2E8F0"))
            st.plotly_chart(fig_w, use_container_width=True)
        else:
            st.caption("No wearable data for this period.")
    else:
        st.caption("No confirmed measurements for this organ yet. Upload a lab report on the **Health Records** page.")

render_safety_footer()
