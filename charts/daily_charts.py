import streamlit as st
import pandas as pd
import plotly.express as px


def render_daily_trade_chart(filtered_df: pd.DataFrame, filter_option: str):
    fig = px.bar(filtered_df, x="Day", y="Total_Trades", text="Total_Trades")
    fig.update_traces(textposition="outside")
    fig.update_layout(bargap=0.3)
    fig.update_traces(marker_line_width=0)
    st.write(f"Daily Total Trades ({filter_option})")
    st.plotly_chart(fig, use_container_width=False)


def render_daily_account_chart(filtered_df: pd.DataFrame):
    fig = px.bar(filtered_df, x="Day", y="Account_Status", text="Account_Status")
    fig.update_traces(textposition="outside")
    fig.update_layout(bargap=0.3)
    fig.update_traces(marker_line_width=0)
    st.plotly_chart(fig, use_container_width=True)
