import streamlit as st
import pandas as pd
from charts.candle_charts import render_candle_charts
from utils.helpers import render_tip_banner

def compute_candle_stats(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = df.copy()
    df["Body"] = df["Close Price"] - df["Open Price"]
    df["Abs_Body"] = df["Body"].abs()

    doji_threshold = df["Abs_Body"].quantile(0.10)
    strong_threshold = df["Abs_Body"].quantile(0.75)

    def classify_candle(row):
        if row["Abs_Body"] <= doji_threshold:
            return "Doji"
        elif row["Abs_Body"] >= strong_threshold:
            return "Strong Buying" if row["Body"] > 0 else "Strong Selling"
        else:
            return "Normal"

    df["Candle_Type"] = df.apply(classify_candle, axis=1)

    candle_stats = (
        df.groupby("Candle_Type")
        .agg(
            Total_Trades=("Income", "count"),
            Wins=("Income", lambda x: (x > 0).sum()),
            Losses=("Income", lambda x: (x == 0).sum()),
            Profit=("Amount", lambda x: x[df.loc[x.index, "Income"] > 0].sum()),
            Lost=("Amount", lambda x: x[df.loc[x.index, "Income"] == 0].sum()),
            Earned=("Income", lambda x: x[x > 0].sum()),
        )
        .reset_index()
    )
    candle_stats["Win_Rate"] = (candle_stats["Wins"] / candle_stats["Total_Trades"] * 100).round(2)
    candle_stats["Net"] = (candle_stats["Earned"] - (candle_stats["Profit"] + candle_stats["Lost"])).round(2)

    candle_order = ["Strong Buying", "Strong Selling", "Doji", "Normal"]
    candle_stats["Candle_Type"] = pd.Categorical(candle_stats["Candle_Type"], categories=candle_order, ordered=True)
    candle_stats = candle_stats.sort_values("Candle_Type")
    candle_stats.index = range(1, len(candle_stats) + 1)

    display = candle_stats.copy()
    display["Profit"] = "+$" + display["Profit"].round(2).astype(str)
    display["Lost"] = "-$" + display["Lost"].round(2).astype(str)
    display["Win_Rate"] = display["Win_Rate"].astype(str) + "%"

    return candle_stats, display


def render_candle_stats(candle_stats: pd.DataFrame, display_candle_stats: pd.DataFrame):
    render_tip_banner("Candles don't guarantee direction—they reveal pressure.", accent="#64748B")

    net_total = candle_stats["Net"].sum()
    r1, r2, r3, r4, r5, r6, r7 = st.columns(7)
    with r7:
        if net_total > 0:
            st.success(f"Profit : +{net_total:.2f}₹")
        else:
            st.error(f"Loss : {net_total:.2f}₹")

    st.write("### Candle Type Performance (Strong Buying / Strong Selling / Doji / Normal)")
    st.dataframe(
        display_candle_stats[["Candle_Type", "Total_Trades", "Wins", "Losses", "Win_Rate", "Profit", "Lost", "Net"]],
        use_container_width=True,
        hide_index=True,
    )
    render_candle_charts(candle_stats)
