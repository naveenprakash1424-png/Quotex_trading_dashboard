import streamlit as st
from pages._guard import require_data
from analytics.amount_analysis import compute_amount_stats, render_amount_analysis

df = require_data()

st.title("💰 Amount-wise Performance")
st.caption(
    "Pick any stake amount using the radio buttons below. "
    "See its profit & loss in detail, then compare it against every other amount you've traded."
)

data = compute_amount_stats(df)
render_amount_analysis(data)
