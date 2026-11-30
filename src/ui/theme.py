"""Clean clinical medical UI/UX CSS theme for BioTwin AI."""

from __future__ import annotations

import streamlit as st

_CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');

:root {
    --bg-clinical: #F4F8FB;
    --bg-card: #FFFFFF;
    --med-blue: #0284C7;
    --med-blue-dark: #0369A1;
    --med-teal: #0D9488;
    --border-clinical: #DCE6F1;
    --text-primary: #0F172A;
    --text-secondary: #334155;
    --text-muted: #64748B;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--text-primary);
}

h1, h2, h3, .biotwin-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    letter-spacing: -0.02em;
    color: var(--text-primary);
}

.stApp {
    background:
        radial-gradient(circle at 10% 5%, rgba(2, 132, 199, 0.05), transparent 35%),
        radial-gradient(circle at 90% 90%, rgba(13, 148, 136, 0.05), transparent 40%),
        var(--bg-clinical);
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid var(--border-clinical);
}

.biotwin-card {
    background: var(--bg-card);
    border: 1px solid var(--border-clinical);
    border-radius: 12px;
    padding: 1.05rem 1.25rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
    margin-bottom: 0.75rem;
}

.biotwin-card:hover {
    transform: translateY(-1px);
    border-color: rgba(2, 132, 199, 0.45);
    box-shadow: 0 6px 20px rgba(2, 132, 199, 0.08);
}

.biotwin-badge {
    display: inline-block;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    background: rgba(2, 132, 199, 0.10);
    color: var(--med-blue-dark);
    border: 1px solid rgba(2, 132, 199, 0.25);
}

.biotwin-badge-demo {
    background: #FEF3C7;
    color: #B45309;
    border: 1px solid #FDE68A;
}

.biotwin-header {
    padding: 0.4rem 0 0.95rem 0;
    border-bottom: 1px solid var(--border-clinical);
    margin-bottom: 1.2rem;
}

.biotwin-subtitle {
    color: var(--text-muted);
    font-size: 0.95rem;
    margin-top: 0.25rem;
}

@keyframes pulseClinical {
    0% { box-shadow: 0 0 0 0 rgba(13, 148, 136, 0.35); }
    70% { box-shadow: 0 0 0 8px rgba(13, 148, 136, 0); }
    100% { box-shadow: 0 0 0 0 rgba(13, 148, 136, 0); }
}

.pulse-dot {
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--med-teal);
    margin-right: 8px;
    animation: pulseClinical 2.4s infinite;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid var(--border-clinical);
    border-left: 3px solid var(--med-blue);
    border-radius: 10px;
    padding: 0.85rem 1rem;
    box-shadow: 0 1px 6px rgba(15, 23, 42, 0.04);
    font-variant-numeric: tabular-nums;
}

[data-testid="stMetricLabel"] {
    color: var(--text-muted) !important;
    font-weight: 500;
}

[data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-weight: 700;
}

.stButton > button {
    border-radius: 8px;
    font-weight: 500;
    transition: all 0.16s ease;
}

[data-testid="stDataFrame"], .stAlert {
    border-radius: 10px;
}
</style>
"""


def apply_biotwin_theme() -> None:
    """Inject BioTwin AI clinical medical UI/UX CSS into the current Streamlit page."""
    st.markdown(_CUSTOM_CSS, unsafe_allow_html=True)
