"""
Shared helper imported by every data page.
Call `require_data()` at the top of each page — it stops rendering
and shows a friendly prompt if no CSV has been uploaded yet.
"""
import streamlit as st


def require_data():
    """Return the dataframe from session state, or stop the page."""
    if st.session_state.get("df") is None:
        st.warning("⚠️ No data loaded yet. Please go to **📂 Upload** first.")
        st.stop()
    return st.session_state.df
