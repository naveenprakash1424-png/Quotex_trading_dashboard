import streamlit as st
from pages._guard import require_data
from analytics.direction_analysis import compute_direction_stats, render_direction_stats
from utils.export_helpers import export_section
import pandas as pd

df = require_data()

st.title("🔀 UP / DOWN Direction Analysis")
up_stats, down_stats = compute_direction_stats(df)
render_direction_stats(up_stats, down_stats)

st.write("---")
combined = pd.DataFrame([{"Direction": "UP", **up_stats}, {"Direction": "DOWN", **down_stats}])
export_section(combined, "direction_analysis")
