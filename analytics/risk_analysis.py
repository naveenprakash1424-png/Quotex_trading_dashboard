import streamlit as st
import pandas as pd
import numpy as np
from charts.risk_charts import render_risk_charts


def compute_risk(df: pd.DataFrame, win_rate: float, risk_reward_ratio: float, streak_summary: pd.DataFrame, total_trades: int) -> dict:
    risk_df = df.sort_values("Open Time").reset_index(drop=True).copy()
    risk_df["Trade_PL"] = np.where(
        risk_df["Income"] > 0, risk_df["Income"] - risk_df["Amount"], -risk_df["Amount"]
    )
    risk_df["Cumulative_PL"] = risk_df["Trade_PL"].cumsum()
    risk_df["Running_Peak"] = risk_df["Cumulative_PL"].cummax()
    risk_df["Drawdown"] = risk_df["Cumulative_PL"] - risk_df["Running_Peak"]

    max_drawdown = round(risk_df["Drawdown"].min(), 2)
    avg_stake = round(risk_df["Amount"].mean(), 2) if total_trades else 0
    stake_std = round(risk_df["Amount"].std(), 2) if total_trades else 0
    stake_cv = round((stake_std / avg_stake) * 100, 2) if avg_stake else 0

    largest_single_loss = (
        round(risk_df.loc[risk_df["Income"] == 0, "Amount"].max(), 2)
        if (risk_df["Income"] == 0).any() else 0
    )
    largest_single_win = (
        round(risk_df.loc[risk_df["Income"] > 0, "Income"].max(), 2)
        if (risk_df["Income"] > 0).any() else 0
    )
    total_capital_risked = round(risk_df["Amount"].sum(), 2)

    worst_loss_streak_amount = (
        round(streak_summary.loc[streak_summary["Result"] == "Loss", "Streak_Net"].min(), 2)
        if (streak_summary["Result"] == "Loss").any() else 0
    )

    p = win_rate / 100
    q = 1 - p
    b = risk_reward_ratio if risk_reward_ratio else 1
    if p > 0 and (q / max(b, 0.01)) < 1:
        risk_of_ruin = round(((q / max(b, 0.01)) / p) ** 3 * 100, 2)
        risk_of_ruin = min(risk_of_ruin, 100.0)
    else:
        risk_of_ruin = 100.0

    return dict(
        risk_df=risk_df,
        max_drawdown=max_drawdown,
        avg_stake=avg_stake,
        stake_cv=stake_cv,
        largest_single_loss=largest_single_loss,
        largest_single_win=largest_single_win,
        total_capital_risked=total_capital_risked,
        worst_loss_streak_amount=worst_loss_streak_amount,
        risk_of_ruin=risk_of_ruin,
    )


def render_risk(data: dict):
    st.write("---")
    st.write("## 🛡️ Risk Analysis")
    st.write("### Risk Snapshot")

    r1c1, r1c2, r1c3, r1c4 = st.columns(4)
    r1c1.metric("Max Drawdown", f"₹{data['max_drawdown']}")
    r1c2.metric("Avg Stake / Trade", f"₹{data['avg_stake']}")
    r1c3.metric("Stake Variability (CV)", f"{data['stake_cv']}%")
    r1c4.metric("Largest Single Loss", f"-₹{data['largest_single_loss']}")

    r2c1, r2c2, r2c3, r2c4 = st.columns(4)
    r2c1.metric("Largest Single Win", f"+₹{data['largest_single_win']}")
    r2c2.metric("Total Capital Risked", f"₹{data['total_capital_risked']}")
    r2c3.metric("Worst Loss Streak (₹)", f"₹{data['worst_loss_streak_amount']}")
    r2c4.metric("Risk-of-Ruin (approx.)", f"{data['risk_of_ruin']}%")

    st.info(
        "Risk-of-Ruin above is a simplified heuristic based on win rate and risk-reward ratio, "
        "not a formal statistical model — treat it as a directional indicator only."
    )
    render_risk_charts(data["risk_df"])
