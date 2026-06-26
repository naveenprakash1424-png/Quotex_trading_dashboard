import streamlit as st
from pages._guard import require_data
from analytics.daily_analysis import compute_daily_stats, render_daily_stats
from utils.export_helpers import export_section

df = require_data()

st.title("📅 Daily Performance")
daily_stats = compute_daily_stats(df)
render_daily_stats(df, daily_stats)

st.write("---")
export_section(daily_stats, "daily_performance")
