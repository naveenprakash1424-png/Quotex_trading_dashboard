import streamlit as st
import pandas as pd
from utils.helpers import render_tip_banner


def compute_direction_stats(df: pd.DataFrame) -> tuple[dict, dict]:
    def _stats(sub: pd.DataFrame) -> dict:
        total = len(sub)
        wins = int((sub["Income"] > 0).sum())
        losses = int((sub["Income"] == 0).sum())
        win_rate = round((wins / total) * 100, 2) if total else 0
        net = round(
            sub.loc[sub["Income"] > 0, "Income"].sum()
            - sub.loc[sub["Income"] == 0, "Amount"].sum(),
            2,
        )
        return dict(total=total, wins=wins, losses=losses, win_rate=win_rate, net=net)

    up_stats = _stats(df[df["Direction"] == "UP"])
    down_stats = _stats(df[df["Direction"] == "DOWN"])
    return up_stats, down_stats


def render_direction_stats(up: dict, down: dict):
    render_tip_banner("The trend is your guide, not your guarantee.", accent="#44C662")

    st.write("## 🟢 UP / CALL Statistics")
    u1, u2, u3, u4, u5 = st.columns(5)
    u1.metric("Total UP Trades", up["total"])
    u2.metric("UP Wins", up["wins"])
    u3.metric("UP Losses", up["losses"])
    u4.metric("UP Win Rate", f"{up['win_rate']}%")
    u5.metric("Net Profit (UP)", f"₹{up['net']}")

    st.write("## 🔴 DOWN / PUT Statistics")
    d1, d2, d3, d4, d5 = st.columns(5)
    d1.metric("Total DOWN Trades", down["total"])
    d2.metric("DOWN Wins", down["wins"])
    d3.metric("DOWN Losses", down["losses"])
    d4.metric("DOWN Win Rate", f"{down['win_rate']}%")
    d5.metric("Net Profit (DOWN)", f"₹{down['net']}")
