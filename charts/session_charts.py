import streamlit as st
import pandas as pd
import plotly.express as px


def render_session_charts(data: dict):
    fig_hour = px.bar(data["hourly_stats"], x="Hour", y="Net", text="Net", title="Net P/L by Hour of Day")
    fig_hour.update_traces(textposition="outside")
    st.plotly_chart(fig_hour, use_container_width=True)

    fig_wd = px.bar(data["weekday_stats"], x="Weekday", y="Net", text="Net", title="Net P/L by Weekday")
    fig_wd.update_traces(textposition="outside")
    st.plotly_chart(fig_wd, use_container_width=True)

    fig_session = px.bar(data["session_stats"], x="Session", y="Net", text="Net", title="Net P/L by Session")
    fig_session.update_traces(textposition="outside")
    st.plotly_chart(fig_session, use_container_width=True)
