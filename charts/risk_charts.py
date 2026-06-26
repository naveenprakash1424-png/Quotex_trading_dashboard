import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def render_risk_charts(risk_df: pd.DataFrame):
    st.write("### Equity Curve & Drawdown")

    fig_eq = go.Figure()
    fig_eq.add_trace(go.Scatter(
        x=risk_df["Open Time"], y=risk_df["Cumulative_PL"],
        mode="lines", name="Equity Curve", line=dict(color="#2ca02c"),
    ))
    fig_eq.add_trace(go.Scatter(
        x=risk_df["Open Time"], y=risk_df["Running_Peak"],
        mode="lines", name="Running Peak", line=dict(color="#888888", dash="dash"),
    ))
    fig_eq.update_layout(
        title="Equity Curve vs Running Peak",
        xaxis_title="Time",
        yaxis_title="Cumulative P/L (₹)",
    )
    st.plotly_chart(fig_eq, use_container_width=True)

    fig_dd = px.area(risk_df, x="Open Time", y="Drawdown", title="Drawdown Over Time")
    fig_dd.update_traces(line_color="#d62728")
    st.plotly_chart(fig_dd, use_container_width=True)

    st.write("### Position Sizing Over Time")
    fig_stake = px.line(risk_df, x="Open Time", y="Amount", title="Stake Size Over Time")
    st.plotly_chart(fig_stake, use_container_width=True)
