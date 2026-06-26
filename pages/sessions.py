import streamlit as st
from pages._guard import require_data
from analytics.session_analysis import compute_session_stats, render_session_analysis
from utils.export_helpers import export_section

df = require_data()

st.title("⏰ Time & Session Analysis")
general = st.session_state.general

session_data = compute_session_stats(df, general["total_trades"])
render_session_analysis(session_data)

st.write("---")
if "session_df" in session_data:
    export_section(session_data["session_df"], "session_analysis")
else:
    export_section(df[["Open Time", "Close Time", "Pair", "Income", "Amount"]].copy(), "session_raw")
