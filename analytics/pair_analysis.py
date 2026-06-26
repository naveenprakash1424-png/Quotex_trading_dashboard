import streamlit as st
import pandas as pd


def compute_pair_stats(df: pd.DataFrame) -> pd.DataFrame:
    pair_net = (
        df.groupby("Pair")
        .apply(
            lambda x: x.loc[x["Income"] > 0, "Income"].sum()
            - x.loc[x["Income"] == 0, "Amount"].sum()
        )
        .reset_index(name="Net")
    )
    pair_counts = df.groupby("Pair").size().reset_index(name="Count")
    return pair_net.merge(pair_counts, on="Pair")


def compute_daily_highlights(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("Day")
        .apply(
            lambda x: x.loc[x["Income"] > 0, "Income"].sum()
            - x.loc[x["Income"] == 0, "Amount"].sum()
        )
        .reset_index(name="Net")
    )


def render_pair_highlights(df: pd.DataFrame, total_trades: int, pair_stats: pd.DataFrame):
    daily_net = compute_daily_highlights(df)
    best_day_row = daily_net.loc[daily_net["Net"].idxmax()]
    worst_day_row = daily_net.loc[daily_net["Net"].idxmin()]
    most_traded_pair = pair_stats.loc[pair_stats["Count"].idxmax(), "Pair"]
    best_pair_row = pair_stats.loc[pair_stats["Net"].idxmax()]
    worst_pair_row = pair_stats.loc[pair_stats["Net"].idxmin()]

    st.write("## ⭐ Extra Highlights")
    h1, h2, h3 = st.columns(3)
    h1.metric("Best Trading Day", str(best_day_row["Day"]), f"₹{best_day_row['Net']:.2f}")
    h2.metric("Worst Trading Day", str(worst_day_row["Day"]), f"₹{worst_day_row['Net']:.2f}")
    h3.metric("Most Traded Pair", most_traded_pair)

    h4, h5, _ = st.columns(3)
    h4.metric("Best Performing Pair", best_pair_row["Pair"], f"₹{best_pair_row['Net']:.2f}")
    h5.metric("Worst Performing Pair", worst_pair_row["Pair"], f"₹{worst_pair_row['Net']:.2f}")
