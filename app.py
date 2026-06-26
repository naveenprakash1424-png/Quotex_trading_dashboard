import streamlit as st
from data.loader import load_data

st.set_page_config(
    page_title="Quotex Trading Analytics",
    page_icon="📊",
    layout="wide",
)

# ── Upload lives in session_state so every page can access it ──
if "df" not in st.session_state:
    st.session_state.df = None
if "general" not in st.session_state:
    st.session_state.general = None
if "streak_data" not in st.session_state:
    st.session_state.streak_data = None

# ── Pages ──
pages = [
    st.Page("pages/upload.py",         title="Upload",              icon="📂", default=True),
    st.Page("pages/overview.py",       title="Overview",            icon="📊"),
    st.Page("pages/ai_recommendations.py", title="AI Recommendations", icon="🤖"),
    st.Page("pages/profit_reality.py", title="Profit Reality",      icon="💡"),
    st.Page("pages/amount_analysis.py",  title="Amount Analysis",     icon="💰"),
    st.Page("pages/direction.py",      title="UP / DOWN",           icon="🔀"),
    st.Page("pages/daily.py",          title="Daily",               icon="📅"),
    st.Page("pages/pairs.py",          title="Pairs",               icon="💱"),
    st.Page("pages/streaks.py",        title="Streaks",             icon="🔗"),
    st.Page("pages/behavior.py",       title="Behavior",            icon="🧠"),
    st.Page("pages/candles.py",        title="Candles",             icon="🕯️"),
    st.Page("pages/martingale.py",     title="Martingale",          icon="🎯"),
    st.Page("pages/risk.py",           title="Risk",                icon="🛡️"),
    st.Page("pages/sessions.py",       title="Sessions",            icon="⏰"),
    st.Page("pages/scorecard.py",      title="Scorecard",           icon="🏆"),
]

nav = st.navigation(pages)
nav.run()
