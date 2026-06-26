import streamlit as st
from pages._guard import require_data
from analytics.scorecard import render_scorecard

require_data()

st.title("🏆 Dashboard Scorecard")
render_scorecard()
