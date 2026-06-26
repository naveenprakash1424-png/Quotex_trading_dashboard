import streamlit as st
from pages._guard import require_data
from analytics.candle_analysis import compute_candle_stats, render_candle_stats
from utils.export_helpers import export_section

df = require_data()

st.title("🕯️ Candle Type Performance")
st.caption(
    "Candles are classified using the trade's Open/Close price body size relative to the "
    "dataset's own distribution (no High/Low needed)."
)
candle_stats, display_candle_stats = compute_candle_stats(df)
render_candle_stats(candle_stats, display_candle_stats)

st.write("---")
export_section(display_candle_stats, "candle_analysis")
