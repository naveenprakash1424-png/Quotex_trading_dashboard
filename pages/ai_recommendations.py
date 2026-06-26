import streamlit as st
import pandas as pd
from pages._guard import require_data
from analytics.ai_recommendations import compute_ai_recommendations, render_ai_recommendations
from utils.export_helpers import export_section

df = require_data()

st.title("🤖 AI Recommendations")

general = st.session_state.general
streak_data = st.session_state.streak_data

ai_data = compute_ai_recommendations(df, general, streak_data)
render_ai_recommendations(ai_data)

st.write("---")
recs_df = pd.DataFrame([
    {
        "Severity": r["severity"].title(),
        "Category": r["category"],
        "Title": r["title"],
        "Message": r["message"],
        "Action": r["action"],
        "Metric": r["metric"],
    }
    for r in ai_data["recommendations"]
])
export_section(
    recs_df,
    "ai_recommendations",
    extra_dicts={"Health Score Breakdown": ai_data["health_breakdown"].to_dict(orient="records")},
)
