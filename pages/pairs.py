import streamlit as st
from pages._guard import require_data
from analytics.pair_analysis import compute_pair_stats, render_pair_highlights
from utils.export_helpers import export_section

df = require_data()

st.title("💱 Pair Analysis")
pair_stats = compute_pair_stats(df)
render_pair_highlights(df, st.session_state.general["total_trades"], pair_stats)

st.write("---")
export_section(pair_stats, "pair_analysis")
