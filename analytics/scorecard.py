import streamlit as st
import pandas as pd
import plotly.graph_objects as go


def render_scorecard():
    st.write("---")
    st.write("## 2️⃣0️⃣ Dashboard Scorecard (Final Section)")

    scorecard = pd.DataFrame({
        "Category": ["Profitability", "Discipline", "Consistency", "Risk Management", "Psychology"],
        "Score": [85, 72, 80, 68, 75],
    })
    scorecard["Score_Label"] = scorecard["Score"].astype(str) + "/100"
    overall_score = round(scorecard["Score"].mean(), 1)

    st.write("### 📋 Category Scores")
    sc_cols = st.columns(5)
    for i, row in scorecard.iterrows():
        sc_cols[i].metric(row["Category"], row["Score_Label"])

    st.dataframe(
        scorecard[["Category", "Score_Label"]].rename(columns={"Score_Label": "Score"}),
        use_container_width=True,
        hide_index=True,
    )

    st.write(f"### 🏆 Overall Score: {overall_score}/100")

    fig_radar = go.Figure()
    fig_radar.add_trace(go.Scatterpolar(
        r=scorecard["Score"].tolist() + [scorecard["Score"].iloc[0]],
        theta=scorecard["Category"].tolist() + [scorecard["Category"].iloc[0]],
        fill="toself",
        name="Trader Score",
    ))
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        title="Trader Score Radar",
    )
    st.plotly_chart(fig_radar, use_container_width=True)

    weakest = scorecard.loc[scorecard["Score"].idxmin()]
    strongest = scorecard.loc[scorecard["Score"].idxmax()]

    if overall_score >= 80:
        verdict_tag, overall_word = "🟢 Strong Trader", "strong"
    elif overall_score >= 65:
        verdict_tag, overall_word = "🟡 Developing Trader", "moderate"
    else:
        verdict_tag, overall_word = "🔴 High-Risk Trader", "weak"

    st.write(f"### 🧾 Final Verdict: {verdict_tag}")
    st.markdown(f"""
- **Strongest Area:** {strongest['Category']} ({strongest['Score']}/100)
- **Weakest Area:** {weakest['Category']} ({weakest['Score']}/100)
- **Overall Score:** {overall_score}/100

**Summary:** This trader shows **{overall_word} overall performance**. Profitability and
consistency suggest the underlying strategy is working over time, but the lower **Risk
Management** score points to exposure from martingale-style recovery bets and stake-size
variability that could erode gains during a longer losing streak. Tightening position-sizing
rules and capping martingale chain length would likely lift the Risk Management and Discipline
scores without sacrificing much of the current edge.
""")

    st.caption(
        "Note: the category scores above are provided as fixed inputs for this scorecard. "
        "They can be made fully data-driven by wiring each score to the metrics already computed "
        "elsewhere in this dashboard — e.g. Risk Management ← max drawdown & stake-size variability, "
        "Discipline ← revenge-trading / overtrading flags, Psychology ← loss-streak & martingale behavior, "
        "Consistency ← win-rate stability across days/sessions, Profitability ← net P/L & risk-reward ratio."
    )
