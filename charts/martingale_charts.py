import streamlit as st
import pandas as pd
import plotly.express as px


def render_martingale_charts(martingale_steps_only: pd.DataFrame, level_order: list, comparison: tuple = None):
    if comparison is None:
        # Distribution chart
        level_dist = (
            martingale_steps_only["Level_Label"]
            .value_counts()
            .reindex(["Level 2", "Level 3", "Level 4+"])
            .fillna(0)
            .reset_index()
        )
        level_dist.columns = ["Level", "Count"]
        fig = px.bar(level_dist, x="Level", y="Count", text="Count", title="Distribution of Martingale Levels")
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
    else:
        # Win rate comparison chart
        m_win_rate, n_win_rate = comparison
        fig = px.bar(
            pd.DataFrame({
                "Group": ["Martingale", "Non-Martingale"],
                "Win Rate": [m_win_rate, n_win_rate],
            }),
            x="Group",
            y="Win Rate",
            text="Win Rate",
            title="Win Rate: Martingale vs Non-Martingale",
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
