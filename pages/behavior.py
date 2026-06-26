import streamlit as st
from pages._guard import require_data
from analytics.behavior_analysis import render_behavior_analysis
from utils.export_helpers import export_section

df = require_data()

st.title("🧠 Behavior Analysis")
st.caption("Detects revenge trading streaks and overtrading windows.")
render_behavior_analysis(df, st.session_state.streak_data)

st.write("---")
export_section(df[["Open Time", "Close Time", "Pair", "Amount", "Income", "Direction"]].copy(), "behavior_trades")
