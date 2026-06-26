import streamlit as st
from pages._guard import require_data
from analytics.general_stats import render_general_stats
from utils.export_helpers import export_section

require_data()

st.title("📊 General Overview")
render_general_stats(st.session_state.general)

st.write("---")
export_section(
    st.session_state.df,
    "overview_all_trades",
    extra_dicts={"Stats Summary": st.session_state.general},
)
