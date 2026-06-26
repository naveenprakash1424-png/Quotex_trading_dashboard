import streamlit as st


def classify_session(hour: int) -> str:
    """Map an hour (0-23) to a forex trading session label."""
    if 0 <= hour < 7:
        return "Sydney/Asian"
    elif 7 <= hour < 12:
        return "Asian/London Overlap"
    elif 12 <= hour < 16:
        return "London"
    elif 16 <= hour < 21:
        return "London/New York Overlap"
    else:
        return "New York/Late"


def render_tip_banner(message: str, accent: str = "#3B82F6", subtitle: str | None = None):
    """
    Dark-theme callout banner used to surface a short trading-discipline
    reminder at the top of an analysis section.

    IMPORTANT: call this from *inside* a render_* function (i.e. on every
    Streamlit rerun), never at module level — module-level Streamlit calls
    only execute once per server process (the first time the module is
    imported), so the banner would render the first time a page loads and
    then silently disappear on every later visit.
    """
    subtitle_html = (
        f'<div style="color:#9ca3af;font-size:13px;margin-top:4px">{subtitle}</div>'
        if subtitle else ""
    )
    st.markdown(f"""
<div style="padding:14px 18px;border-radius:10px;background:#1f2937;
            border-left:6px solid {accent};margin-bottom:16px">
    <div style="color:#f3f4f6;font-size:15px;font-weight:700;line-height:1.5">{message}</div>
    {subtitle_html}
</div>
""", unsafe_allow_html=True)
