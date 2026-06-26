import streamlit as st
from pages._guard import require_data
from analytics.risk_analysis import compute_risk, render_risk
from utils.export_helpers import export_section

df = require_data()

st.title("🛡️ Risk Analysis")
general    = st.session_state.general
streak_data = st.session_state.streak_data

risk_data = compute_risk(
    df,
    general["win_rate"],
    general["risk_reward_ratio"],
    streak_data["streak_summary"],
    general["total_trades"],
)
render_risk(risk_data)

st.write("---")
export_section(df[["Open Time", "Pair", "Amount", "Income"]].copy(), "risk_trades",
               extra_dicts={"Risk Summary": {k: v for k, v in risk_data.items() if not hasattr(v, "to_dict")}})
