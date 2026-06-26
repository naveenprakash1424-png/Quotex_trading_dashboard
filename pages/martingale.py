import streamlit as st
from pages._guard import require_data
from analytics.martingale_analysis import compute_martingale, render_martingale
from utils.export_helpers import export_section

df = require_data()

st.title("🎯 Martingale Strategy Analysis")
general    = st.session_state.general
streak_data = st.session_state.streak_data

mart_data = compute_martingale(
    df,
    streak_data["streak_df"],
    general["total_trades"],
    general["win_rate"],
    general["risk_reward_ratio"],
)
render_martingale(mart_data)

st.write("---")
export_section(
    mart_data["mart_df"][[
        "ID", "Pair", "Open Time", "Amount", "Income",
        "Result", "Martingale_Level", "Level_Label", "Is_Martingale_Step",
    ]].copy(),
    "martingale_trades",
    extra_dicts={
        "Chains": mart_data["martingale_chains"].to_dict(orient="records"),
        "Level Performance": mart_data["level_perf"].to_dict(orient="records"),
    },
)
