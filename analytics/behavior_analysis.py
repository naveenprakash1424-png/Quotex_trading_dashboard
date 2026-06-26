import streamlit as st
import pandas as pd
import numpy as np
from utils.helpers import render_tip_banner


def render_behavior_analysis(df: pd.DataFrame, streak_data: dict):
    render_tip_banner("Note: One bad trade can erase months of hard work.", accent="#EA580C")

    streak_df = streak_data["streak_df"].copy()
    streak_summary = streak_data["streak_summary"]
    pair_streak_stats = streak_data["pair_streak_stats"]

    revenge_streaks = streak_summary[streak_summary["Loss_Streak_Severity"] == "Revenge Trading"]
    extreme_streaks = streak_summary[streak_summary["Loss_Streak_Severity"] == "Extreme Level"]

    st.write("### Win/Loss Streak Analysis by Pair")
    st.write("#### Streak Length & Money by Pair")
    st.dataframe(pair_streak_stats, use_container_width=True, hide_index=True)

    st.write("#### 🚨 Revenge Trading Streaks (loss streak 4–6 trades)")
    if revenge_streaks.empty:
        st.info("No revenge trading streaks detected.")
    else:
        st.dataframe(
            revenge_streaks[["Pair", "Streak_Length", "Streak_Net"]].sort_values("Streak_Length", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

    st.write("#### 🔴 Extreme Level Streaks (loss streak > 6 trades)")
    if extreme_streaks.empty:
        st.info("No extreme level streaks detected.")
    else:
        st.dataframe(
            extreme_streaks[["Pair", "Streak_Length", "Streak_Net"]].sort_values("Streak_Length", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

    # Overtrading detection
    overtrade_check = df.sort_values("Open Time").set_index("Open Time")
    overtrade_check["Trades_In_Last_Hour"] = overtrade_check["ID"].rolling("1h").count()
    overtrade_check = overtrade_check.reset_index()

    streak_df = streak_df.merge(
        overtrade_check[["ID", "Trades_In_Last_Hour"]], on="ID", how="left"
    )
    streak_df["Is_Overtrading"] = streak_df["Trades_In_Last_Hour"] > 20
    streak_df["Behavior_Flag"] = np.where(
        streak_df["Is_Revenge_Trading"] & streak_df["Is_Overtrading"],
        "Revenge Trading + Overtrading",
        np.where(
            streak_df["Is_Revenge_Trading"],
            "Revenge Trading",
            np.where(streak_df["Is_Overtrading"], "Overtrading", "Normal"),
        ),
    )

    st.write("#### 🚨 Overtrading Windows (>20 trades within 1 hour)")
    overtrading_trades = streak_df[streak_df["Is_Overtrading"]].copy()
    overtrading_trades.index = range(1, len(overtrading_trades) + 1)
    if overtrading_trades.empty:
        st.info("No overtrading periods detected.")
    else:
        st.write(overtrading_trades[["Pair", "Trades_In_Last_Hour"]])
