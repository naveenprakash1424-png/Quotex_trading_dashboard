"""
Reusable export / download helpers for every dashboard page.
"""
import io
import csv
import json
from datetime import datetime
import streamlit as st
import pandas as pd


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def download_csv(df: pd.DataFrame, filename_prefix: str, label: str = "⬇️ Download CSV"):
    """Render a Streamlit download button that exports *df* as CSV."""
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    st.download_button(
        label=label,
        data=buf.getvalue().encode("utf-8"),
        file_name=f"{filename_prefix}_{_timestamp()}.csv",
        mime="text/csv",
    )


def download_json(data: dict | list, filename_prefix: str, label: str = "⬇️ Download JSON"):
    """Render a Streamlit download button that exports *data* as JSON."""
    payload = json.dumps(data, indent=2, default=str)
    st.download_button(
        label=label,
        data=payload.encode("utf-8"),
        file_name=f"{filename_prefix}_{_timestamp()}.json",
        mime="application/json",
    )


def export_section(df: pd.DataFrame, prefix: str, extra_dicts: dict | None = None):
    """
    Render a collapsible export panel with CSV + JSON options.

    Parameters
    ----------
    df           : The main DataFrame for this page/section.
    prefix       : Short snake_case name used in the filename (e.g. "martingale").
    extra_dicts  : Optional dict of {label: dict} for extra JSON exports.
    """
    with st.expander("📥 Export / Download Data", expanded=False):
        cols = st.columns(2 + (len(extra_dicts) if extra_dicts else 0))

        with cols[0]:
            download_csv(df, prefix, label="⬇️ Download CSV")

        with cols[1]:
            # Build a clean JSON-safe version of the dataframe
            records = json.loads(df.to_json(orient="records", date_format="iso", default_handler=str))
            download_json(records, prefix, label="⬇️ Download JSON")

        if extra_dicts:
            for idx, (lbl, payload) in enumerate(extra_dicts.items()):
                with cols[2 + idx]:
                    download_json(payload, f"{prefix}_{lbl.lower().replace(' ', '_')}", label=f"⬇️ {lbl}")
