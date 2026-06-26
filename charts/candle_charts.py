import streamlit as st
import pandas as pd
import plotly.express as px


def render_candle_charts(candle_stats: pd.DataFrame):
    col5, col6 = st.columns(2)

    with col5:
        fig = px.bar(
            candle_stats,
            x="Candle_Type",
            y=["Wins", "Losses"],
            barmode="group",
            text_auto=True,
            title="Wins vs Losses by Candle Type",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col6:
        fig = px.bar(
            candle_stats,
            x="Candle_Type",
            y="Net",
            text="Net",
            title="Net Profit/Loss by Candle Type",
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
