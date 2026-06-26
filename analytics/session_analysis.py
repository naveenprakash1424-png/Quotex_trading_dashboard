import streamlit as st
import pandas as pd
import numpy as np
from charts.session_charts import render_session_charts
from utils.helpers import classify_session, render_tip_banner
# ─────────────────────────────────────────────────────────────
# Candle classifier (mirrors candle_analysis.py so we don't
# create a circular import)
# ─────────────────────────────────────────────────────────────
def _tag_candles(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Body"]     = df["Close Price"] - df["Open Price"]
    df["Abs_Body"] = df["Body"].abs()
    doji_thr   = df["Abs_Body"].quantile(0.10)
    strong_thr = df["Abs_Body"].quantile(0.75)

    def _cls(row):
        if row["Abs_Body"] <= doji_thr:
            return "Doji"
        elif row["Abs_Body"] >= strong_thr:
            return "Strong Buying" if row["Body"] > 0 else "Strong Selling"
        return "Normal"

    df["Candle_Type"] = df.apply(_cls, axis=1)
    return df


# ─────────────────────────────────────────────────────────────
# Compute
# ─────────────────────────────────────────────────────────────
def compute_session_stats(df: pd.DataFrame, total_trades: int) -> dict:
    time_df = _tag_candles(df.copy())
    time_df["Hour"]    = time_df["Open Time"].dt.hour
    time_df["Weekday"] = time_df["Open Time"].dt.day_name()
    time_df["PL"]      = np.where(
        time_df["Income"] > 0,
        time_df["Income"] - time_df["Amount"],
        -time_df["Amount"],
    )
    time_df["Result"]  = np.where(time_df["Income"] > 0, "Win", "Loss")
    time_df["Session"] = time_df["Hour"].apply(classify_session)

    hourly_stats = (
        time_df.groupby("Hour")
        .agg(Total_Trades=("Income", "count"),
             Wins=("Income", lambda x: (x > 0).sum()),
             Net=("PL", "sum"))
        .reset_index()
    )
    hourly_stats["Win_Rate"] = (hourly_stats["Wins"] / hourly_stats["Total_Trades"] * 100).round(2)
    hourly_stats["Net"]      = hourly_stats["Net"].round(2)

    weekday_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    weekday_stats = (
        time_df.groupby("Weekday")
        .agg(Total_Trades=("Income", "count"),
             Wins=("Income", lambda x: (x > 0).sum()),
             Net=("PL", "sum"))
        .reset_index()
    )
    weekday_stats["Win_Rate"] = (weekday_stats["Wins"] / weekday_stats["Total_Trades"] * 100).round(2)
    weekday_stats["Net"]      = weekday_stats["Net"].round(2)
    weekday_stats["Weekday"]  = pd.Categorical(weekday_stats["Weekday"], categories=weekday_order, ordered=True)
    weekday_stats             = weekday_stats.sort_values("Weekday")

    session_order = ["Sydney/Asian","Asian/London Overlap","London","London/New York Overlap","New York/Late"]
    session_stats = (
        time_df.groupby("Session")
        .agg(Total_Trades=("Income", "count"),
             Wins=("Income", lambda x: (x > 0).sum()),
             Net=("PL", "sum"))
        .reset_index()
    )
    session_stats["Win_Rate"] = (session_stats["Wins"] / session_stats["Total_Trades"] * 100).round(2)
    session_stats["Net"]      = session_stats["Net"].round(2)
    session_stats["Losses"]   = session_stats["Total_Trades"] - session_stats["Wins"]
    session_stats["Session"]  = pd.Categorical(session_stats["Session"], categories=session_order, ordered=True)
    session_stats             = session_stats.sort_values("Session")

    duration_bins   = [0, 60, 120, 300, 600, np.inf]
    duration_labels = ["≤1 min","1-2 min","2-5 min","5-10 min",">10 min"]
    time_df["Duration_Bucket"] = pd.cut(time_df["duration_sec"], bins=duration_bins, labels=duration_labels)

    duration_stats = (
        time_df.groupby("Duration_Bucket")
        .agg(Total_Trades=("Income", "count"),
             Wins=("Income", lambda x: (x > 0).sum()),
             Net=("PL", "sum"))
        .reset_index()
    )
    duration_stats["Win_Rate"] = (
        duration_stats["Wins"] / duration_stats["Total_Trades"].replace(0, np.nan) * 100
    ).round(2).fillna(0)
    duration_stats["Net"] = duration_stats["Net"].round(2)

    # Per-session candle breakdown (for worst-session deep dive)
    session_candle_df = (
        time_df.groupby(["Session", "Candle_Type", "Result"])
        .agg(Trades=("Income", "count"),
             Amount_Lost=("Amount", lambda x: x[time_df.loc[x.index, "Result"] == "Loss"].sum()))
        .reset_index()
    )

    avg_duration_sec    = round(time_df["duration_sec"].mean(), 1)    if total_trades else 0
    median_duration_sec = round(time_df["duration_sec"].median(), 1)  if total_trades else 0

    return dict(
        time_df=time_df,
        hourly_stats=hourly_stats,
        weekday_stats=weekday_stats,
        session_stats=session_stats,
        session_candle_df=session_candle_df,
        duration_stats=duration_stats,
        avg_duration_sec=avg_duration_sec,
        median_duration_sec=median_duration_sec,
    )


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────
def _pct_bar(pct: float, color: str, label: str):
    pct = min(max(pct, 0), 100)
    st.markdown(f"""
<div style="font-size:12px;color:#9ca3af;margin-bottom:3px">{label}</div>
<div style="display:flex;height:22px;border-radius:5px;overflow:hidden;
            margin-bottom:10px;background:#374151">
  <div style="width:{pct:.1f}%;background:{color};display:flex;align-items:center;
              padding-left:8px;color:white;font-size:12px;font-weight:700;white-space:nowrap">
    {"" if pct < 12 else f"{pct:.1f}%"}
  </div>
</div>""", unsafe_allow_html=True)


CANDLE_COLORS = {
    "Doji":          "#a78bfa",
    "Normal":        "#60a5fa",
    "Strong Buying": "#34d399",
    "Strong Selling":"#f87171",
}


# ─────────────────────────────────────────────────────────────
# Render
# ─────────────────────────────────────────────────────────────
def render_session_analysis(data: dict):
    st.write("---")
    st.write("## ⏰ Time / Session Analysis")
    render_tip_banner("Not every hour is a trading hour.", accent="#10B981")

    hourly_stats = data["hourly_stats"]
    best_hour_row  = hourly_stats.loc[hourly_stats["Net"].idxmax()]
    worst_hour_row = hourly_stats.loc[hourly_stats["Net"].idxmin()]

    st.write("### Best & Worst Trading Hours")
    t1, t2 = st.columns(2)
    t1.metric("Best Hour",  f"{int(best_hour_row['Hour'])}:00",  f"₹{best_hour_row['Net']:.2f}")
    t2.metric("Worst Hour", f"{int(worst_hour_row['Hour'])}:00", f"₹{worst_hour_row['Net']:.2f}")

    st.write("### Performance by Day of Week")
    st.dataframe(
        data["weekday_stats"][["Weekday","Total_Trades","Wins","Win_Rate","Net"]],
        use_container_width=True, hide_index=True,
    )

    # ── Session table with WORST tag ────────────────────────
    st.write("### Performance by Trading Session")
    st.caption(
        "Sessions are approximated from the hour in your exported Open Time. "
        "Treat boundaries as indicative."
    )

    session_stats = data["session_stats"].copy()
    worst_wr_row  = session_stats.loc[session_stats["Win_Rate"].idxmin()]
    worst_session = worst_wr_row["Session"]
    is_very_bad   = float(worst_wr_row["Win_Rate"]) < 30

    def _tag(row):
        if row["Session"] == worst_session:
            return f"🔴 WORST ({row['Win_Rate']}%)"
        if row["Win_Rate"] == session_stats["Win_Rate"].max():
            return f"🟢 BEST ({row['Win_Rate']}%)"
        if row["Win_Rate"] < 40:
            return f"🟡 WEAK ({row['Win_Rate']}%)"
        return f"✅ {row['Win_Rate']}%"

    session_display = session_stats.copy()
    session_display["Win Rate Tag"] = session_display.apply(_tag, axis=1)
    st.dataframe(
        session_display[["Session","Total_Trades","Wins","Losses","Win Rate Tag","Net"]],
        use_container_width=True, hide_index=True,
    )

    if is_very_bad:
        st.error(
            f"🚨 **{worst_session}** session has a win rate of only "
            f"**{worst_wr_row['Win_Rate']}%** — below the 30% danger threshold. "
            "Avoid trading during this session."
        )
    else:
        st.warning(
            f"⚠️ **{worst_session}** is your worst session with a "
            f"**{worst_wr_row['Win_Rate']}%** win rate."
        )

    st.write("---")

    # ── Worst session deep dive ──────────────────────────────
    st.write(f"### 🔍 Worst Session Deep Dive — **{worst_session}**")

    time_df           = data["time_df"]
    session_candle_df = data["session_candle_df"]

    worst_trades = time_df[time_df["Session"] == worst_session].copy()
    worst_losses = worst_trades[worst_trades["Result"] == "Loss"]
    worst_wins   = worst_trades[worst_trades["Result"] == "Win"]

    w1, w2, w3, w4 = st.columns(4)
    w1.metric("Total Trades in Session",  len(worst_trades))
    w2.metric("Wins",                     len(worst_wins))
    w3.metric("Losses",                   len(worst_losses))
    w4.metric("Win Rate",                 f"{worst_wr_row['Win_Rate']}%")

    # ── Candle breakdown for losses in worst session ─────────
    st.write(f"#### 🕯️ Which Candles Lost Most in {worst_session}?")

    if not worst_losses.empty:
        candle_loss = (
            worst_losses.groupby("Candle_Type")
            .agg(
                Loss_Trades=("Result", "count"),
                Capital_Lost=("Amount", "sum"),
            )
            .reset_index()
            .sort_values("Loss_Trades", ascending=False)
        )
        candle_loss["% of Session Losses"] = (
            candle_loss["Loss_Trades"] / len(worst_losses) * 100
        ).round(1)

        # Cards for each candle type that lost
        cols = st.columns(len(candle_loss))
        top_loss_candle = candle_loss.iloc[0]["Candle_Type"]
        for i, row in candle_loss.iterrows():
            ct     = row["Candle_Type"]
            col    = CANDLE_COLORS.get(ct, "#6b7280")
            is_top = ct == top_loss_candle
            badge  = "💀 BIGGEST LOSER" if is_top else ""
            border = col if is_top else "#4b5563"
            cols[i].markdown(f"""
<div style="border:2px solid {border};border-radius:10px;padding:12px 8px;
            text-align:center;background:#1f2937;margin-bottom:8px">
  <div style="font-size:10px;color:#9ca3af">{badge}</div>
  <div style="font-size:15px;font-weight:800;color:{col}">{ct}</div>
  <div style="font-size:26px;font-weight:900;color:white">{int(row['Loss_Trades'])}</div>
  <div style="font-size:11px;color:#9ca3af">losses</div>
  <div style="font-size:13px;color:#f87171;margin-top:4px">₹{row['Capital_Lost']:.0f} lost</div>
  <div style="font-size:12px;color:#9ca3af">{row['% of Session Losses']}% of session losses</div>
</div>""", unsafe_allow_html=True)

        # Loss bars per candle
        st.write("**Loss Share by Candle Type**")
        for _, row in candle_loss.iterrows():
            ct  = row["Candle_Type"]
            pct = row["% of Session Losses"]
            _pct_bar(pct, CANDLE_COLORS.get(ct, "#6b7280"),
                     f"{ct} — {int(row['Loss_Trades'])} losses ({pct}%)")

        # Table
        st.dataframe(candle_loss, use_container_width=True, hide_index=True)

        st.write(f"**Main loss reason in {worst_session}: "
                 f"{top_loss_candle} candles ({candle_loss.iloc[0]['% of Session Losses']}% of all losses)**")
    else:
        st.info("No losing trades in this session.")

    st.write("---")

    # ── All sessions candle loss breakdown ───────────────────
    st.write("### 🕯️ Candle Loss Breakdown — All Sessions")

    all_session_order = ["Sydney/Asian","Asian/London Overlap","London",
                         "London/New York Overlap","New York/Late"]
    candle_types = ["Doji","Normal","Strong Buying","Strong Selling"]

    for sess in all_session_order:
        sess_trades = time_df[time_df["Session"] == sess]
        if sess_trades.empty:
            continue
        sess_losses  = sess_trades[sess_trades["Result"] == "Loss"]
        sess_wins    = sess_trades[sess_trades["Result"] == "Win"]
        total_t      = len(sess_trades)
        wr           = round(len(sess_wins) / total_t * 100, 1) if total_t else 0
        is_worst_s   = sess == worst_session
        hdr_color    = "#ef4444" if is_worst_s else "#60a5fa"
        tag          = " 🔴 WORST" if is_worst_s else ""

        st.markdown(
            f"<div style='font-size:15px;font-weight:700;color:{hdr_color};"
            f"margin-bottom:4px'>{sess}{tag} — Win Rate {wr}%</div>",
            unsafe_allow_html=True,
        )

        if sess_losses.empty:
            st.write("  No losses in this session.")
            continue

        cl = (
            sess_losses.groupby("Candle_Type")
            .agg(Loss_Trades=("Result","count"), Capital_Lost=("Amount","sum"))
            .reset_index()
        )
        cl["% of Losses"] = (cl["Loss_Trades"] / len(sess_losses) * 100).round(1)
        mini_cols = st.columns(len(candle_types))
        for ci, ct in enumerate(candle_types):
            row_data = cl[cl["Candle_Type"] == ct]
            color    = CANDLE_COLORS[ct]
            if row_data.empty:
                mini_cols[ci].markdown(
                    f"<div style='text-align:center;color:#4b5563;font-size:12px'>"
                    f"{ct}<br>—</div>", unsafe_allow_html=True)
            else:
                r = row_data.iloc[0]
                mini_cols[ci].markdown(f"""
<div style="border:1px solid {color};border-radius:8px;padding:8px;
            text-align:center;background:#111827;margin-bottom:6px">
  <div style="font-size:12px;font-weight:700;color:{color}">{ct}</div>
  <div style="font-size:20px;font-weight:900;color:white">{int(r['Loss_Trades'])}</div>
  <div style="font-size:11px;color:#9ca3af">losses · {r['% of Losses']}%</div>
  <div style="font-size:11px;color:#f87171">₹{r['Capital_Lost']:.0f}</div>
</div>""", unsafe_allow_html=True)

    st.write("---")

    # ── Doji wins recommendation ─────────────────────────────
    st.write("### 🔮 Doji Candle — Special Recommendation")

    all_doji    = time_df[time_df["Candle_Type"] == "Doji"]
    doji_wins   = all_doji[all_doji["Result"] == "Win"]
    doji_losses = all_doji[all_doji["Result"] == "Loss"]

    if all_doji.empty:
        st.info("No Doji candles found in your trade data.")
    else:
        doji_total  = len(all_doji)
        doji_wr     = round(len(doji_wins) / doji_total * 100, 2)
        doji_profit = round((doji_wins["Income"] - doji_wins["Amount"]).sum(), 2)
        doji_loss   = round(doji_losses["Amount"].sum(), 2)
        doji_net    = round(doji_profit - doji_loss, 2)

        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Doji Trades",   doji_total)
        d2.metric("Doji Win Rate", f"{doji_wr}%")
        d3.metric("Doji Profit",   f"₹{doji_profit:.2f}")
        d4.metric("Doji Net P&L",  f"₹{doji_net:.2f}")

        # Per-session doji win rate
        doji_by_session = (
            all_doji.groupby("Session")
            .agg(Trades=("Result","count"),
                 Wins=("Result", lambda x: (x == "Win").sum()))
            .reset_index()
        )
        doji_by_session["Win_Rate"] = (
            doji_by_session["Wins"] / doji_by_session["Trades"] * 100
        ).round(1)

        if doji_wr >= 50:
            st.warning(f"""
⚠️ **Doji candles have a {doji_wr}% win rate in your data — they appear to win.**

However, Doji candles signal **market indecision** — price opened and closed almost at the same level.
This means:
- The move can go **either direction** unpredictably
- A Doji "win" in your data may be luck, not edge
- **Be very careful.** Do not increase stake on Doji candles.
- Recommendation: **Avoid trading Doji candles** or trade them with your **smallest stake only**.
""")
        elif doji_wr >= 35:
            st.warning(f"""
⚠️ **Doji candles have a modest {doji_wr}% win rate.**
They are neither reliable winners nor clear losers. Trade with caution and minimum stake.
""")
        else:
            st.error(f"""
🔴 **Doji candles lose {100 - doji_wr:.1f}% of the time in your data.**
Avoid entering trades on Doji candles entirely.
""")

        # Doji by session table
        st.write("**Doji Win Rate by Session**")
        worst_doji_sess = doji_by_session.loc[doji_by_session["Win_Rate"].idxmin()] \
            if not doji_by_session.empty else None

        def _doji_tag(row):
            if worst_doji_sess is not None and row["Session"] == worst_doji_sess["Session"]:
                return f"🔴 WORST DOJI SESSION ({row['Win_Rate']}%)"
            if row["Win_Rate"] >= 50:
                return f"⚠️ Wins here — be careful ({row['Win_Rate']}%)"
            return f"{row['Win_Rate']}%"

        doji_by_session["Recommendation"] = doji_by_session.apply(_doji_tag, axis=1)
        st.dataframe(doji_by_session, use_container_width=True, hide_index=True)

        # Final recommendation box
        best_doji_sess = doji_by_session.loc[doji_by_session["Win_Rate"].idxmax()] \
            if not doji_by_session.empty else None
        if doji_wr >= 50 and best_doji_sess is not None:
            st.info(
                f"📌 Even though Doji wins {doji_wr}% overall, your **highest Doji win rate** "
                f"is in **{best_doji_sess['Session']}** ({best_doji_sess['Win_Rate']}%). "
                f"If you must trade Dojis, only consider it in that session — and only with minimum stake."
            )

    st.write("---")

    st.write("### Trade Duration Analysis")
    td1, td2 = st.columns(2)
    td1.metric("Avg Trade Duration",    f"{data['avg_duration_sec']} sec")
    td2.metric("Median Trade Duration", f"{data['median_duration_sec']} sec")
    st.dataframe(
        data["duration_stats"][["Duration_Bucket","Total_Trades","Wins","Win_Rate","Net"]],
        use_container_width=True, hide_index=True,
    )

    render_session_charts(data)
