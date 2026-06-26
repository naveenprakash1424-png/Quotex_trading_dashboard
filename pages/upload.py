import streamlit as st
from data.loader import load_data
from analytics.general_stats import compute_general_stats
from analytics.streak_analysis import compute_streak_stats
from utils.export_helpers import export_section

st.title("📂 Upload Trade History")
st.info("Upload your **Quotex Trading CSV** export to unlock the full dashboard.")

uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])

if uploaded_file is not None:
    with st.spinner("Loading and processing data…"):
        df = load_data(uploaded_file)
        general = compute_general_stats(df)
        streak_data = compute_streak_stats(df)

        st.session_state.df = df
        st.session_state.general = general
        st.session_state.streak_data = streak_data

    st.success(
        f"✅ Loaded **{general['total_trades']} trades** across "
        f"**{general['trading_days']} trading days**. "
        f"Use the sidebar to explore each section."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Trades",  general["total_trades"])
    c2.metric("Win Rate",      f"{general['win_rate']}%")
    c3.metric("Net P/L",       f"₹{general['net_pl']}")
    c4.metric("Trading Days",  general["trading_days"])

    st.write("---")
    st.write("### 📥 Export Raw Trade Data")
    export_section(
        df,
        "raw_trades",
        extra_dicts={"General Stats": general},
    )

elif st.session_state.df is not None:
    st.success(
        "✅ Data already loaded — use the sidebar to navigate. "
        "Re-upload a file here to replace it."
    )
    st.write("---")
    st.write("### 📥 Export Raw Trade Data")
    export_section(
        st.session_state.df,
        "raw_trades",
        extra_dicts={"General Stats": st.session_state.general},
    )
else:
    st.warning("No file uploaded yet. Please choose a CSV file above.")
