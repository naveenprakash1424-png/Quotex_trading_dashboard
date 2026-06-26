import streamlit as st
from pages._guard import require_data
from analytics.profit_reality import compute_profit_reality, render_profit_reality

df = require_data()

st.title("💡 Profit Reality Check")
st.caption(
    "Breaks down how much of your profit & loss truly came from normal trading "
    "versus martingale-escalated chains — so you can see if you're actually "
    "a good trader or just a martingale user."
)

streak_data = st.session_state.streak_data
data = compute_profit_reality(df, streak_data["streak_df"])
render_profit_reality(data)
