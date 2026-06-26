import streamlit as st
import pandas as pd
from charts.daily_charts import render_daily_trade_chart, render_daily_account_chart


def compute_daily_stats(df: pd.DataFrame) -> pd.DataFrame:
    daily = (
        df.groupby("Day")
        .agg(
            Total_Trades=("Income", "count"),
            Wins=("Income", lambda x: (x > 0).sum()),
            Losses=("Income", lambda x: (x == 0).sum()),
            Earned=("Income", lambda x: x[x > 0].sum()),
            Profit=("Amount", lambda x: x[df.loc[x.index, "Income"] > 0].sum()),
            Lost=("Amount", lambda x: x[df.loc[x.index, "Income"] == 0].sum()),
        )
        .reset_index()
    )
    daily["Account_Status"] = (
        daily["Earned"] - (daily["Profit"] + daily["Lost"]).round(2)
    ).astype(str) + "₹"
    daily.index = range(1, len(daily) + 1)
    daily["Total_Trade_Wins"] = daily["Wins"]
    daily["Total_Trade_Losses"] = daily["Losses"]
    daily["Profit"] = "+₹" + daily["Profit"].astype(str)
    daily["Lost"] = "-₹" + daily["Lost"].astype(str)
    return daily


def render_daily_stats(df: pd.DataFrame, daily_stats: pd.DataFrame):
    st.write("### Daily Performance Overview")

    table_df = daily_stats[["Day", "Total_Trades", "Total_Trade_Wins", "Total_Trade_Losses", "Account_Status"]]
    styled_df = (
        table_df.style
        .set_properties(**{"text-align": "center"})
        .set_table_styles([
            {"selector": "th", "props": [("text-align", "center")]},
            {"selector": "td", "props": [("text-align", "center")]},
        ])
    )

    c1, _ = st.columns(2)
    with c1:
        st.dataframe(styled_df, use_container_width=True, hide_index=True)
        st.info("Account_Status : Overall Your account in How much Profit or Loss amount")

    filter_option = st.radio(
        "Total Trades Filter",
        options=["Today", "Yesterday", "This Week", "This Month", "Year", "All"],
        horizontal=True,
        key="daily_trades_filter",
    )

    today = pd.Timestamp.now().normalize()
    if filter_option == "Today":
        mask = pd.to_datetime(daily_stats["Day"]) == today
    elif filter_option == "Yesterday":
        mask = pd.to_datetime(daily_stats["Day"]) == (today - pd.Timedelta(days=1))
    elif filter_option == "This Week":
        start_week = today - pd.Timedelta(days=today.weekday())
        mask = pd.to_datetime(daily_stats["Day"]) >= start_week
    elif filter_option == "This Month":
        mask = (pd.to_datetime(daily_stats["Day"]).dt.month == today.month) & (
            pd.to_datetime(daily_stats["Day"]).dt.year == today.year
        )
    elif filter_option == "Year":
        mask = pd.to_datetime(daily_stats["Day"]).dt.year == today.year
    else:
        mask = pd.Series([True] * len(daily_stats), index=daily_stats.index)

    filtered = daily_stats[mask]
    render_daily_trade_chart(filtered, filter_option)
    render_daily_account_chart(filtered)
