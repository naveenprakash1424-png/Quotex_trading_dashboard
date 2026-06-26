import streamlit as st
from pages._guard import require_data
from utils.export_helpers import export_section

require_data()

streak_data    = st.session_state.streak_data
pair_streak_stats = streak_data["pair_streak_stats"]
streak_summary    = streak_data["streak_summary"]

st.title("🔗 Win / Loss Streak Analysis")

st.write("### Streak Length & Money by Pair")
st.dataframe(pair_streak_stats, use_container_width=True, hide_index=True)

revenge_streaks = streak_summary[streak_summary["Loss_Streak_Severity"] == "Revenge Trading"]
extreme_streaks = streak_summary[streak_summary["Loss_Streak_Severity"] == "Extreme Level"]

st.write("### 🚨 Revenge Trading Streaks (loss streak 4–6 trades)")
if revenge_streaks.empty:
    st.info("No revenge trading streaks detected.")
else:
    st.dataframe(
        revenge_streaks[["Pair", "Streak_Length", "Streak_Net"]].sort_values("Streak_Length", ascending=False),
        use_container_width=True, hide_index=True,
    )

st.write("### 🔴 Extreme Level Streaks (loss streak > 6 trades)")
if extreme_streaks.empty:
    st.info("No extreme level streaks detected.")
else:
    st.dataframe(
        extreme_streaks[["Pair", "Streak_Length", "Streak_Net"]].sort_values("Streak_Length", ascending=False),
        use_container_width=True, hide_index=True,
    )

st.write("---")
export_section(streak_summary, "streak_analysis",
               extra_dicts={"Pair Streaks": pair_streak_stats.to_dict(orient="records")})
