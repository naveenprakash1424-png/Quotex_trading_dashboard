"""
AI Recommendations Engine
──────────────────────────
Synthesizes every analytics module already in this dashboard (risk,
martingale, streaks/behavior, sessions, pairs, candles, direction,
weekday) into a single prioritized list of plain-English, actionable
recommendations — plus a data-driven 0-100 "Trading Health Score".

This is a rule-based engine (not a black-box ML model): every
recommendation is traceable to a specific number already computed
elsewhere in the dashboard, so it stays consistent with every other
page.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from analytics.risk_analysis import compute_risk
from analytics.martingale_analysis import compute_martingale
from analytics.session_analysis import compute_session_stats
from analytics.pair_analysis import compute_pair_stats
from analytics.candle_analysis import compute_candle_stats
from analytics.direction_analysis import compute_direction_stats

MIN_SAMPLE = 5  # minimum trades before we trust a slice enough to comment on it

SEVERITY_ORDER = {"critical": 0, "warning": 1, "opportunity": 2, "positive": 3}
SEVERITY_STYLE = {
    "critical":    dict(color="#ef4444", bg="#2a1414", icon="🔴", label="Critical"),
    "warning":     dict(color="#f97316", bg="#2a1d12", icon="🟠", label="Warning"),
    "opportunity": dict(color="#60a5fa", bg="#11203a", icon="🔵", label="Opportunity"),
    "positive":    dict(color="#34d399", bg="#0f2a22", icon="🟢", label="Strength"),
}


# ─────────────────────────────────────────────────────────────
# Small local helper (mirrors behavior_analysis.py's overtrading
# detector, kept here so this module has no Streamlit-render
# dependency on that page)
# ─────────────────────────────────────────────────────────────
def _count_overtrading_windows(df: pd.DataFrame) -> int:
    check = df.sort_values("Open Time").set_index("Open Time").copy()
    check["Trades_In_Last_Hour"] = check["ID"].rolling("1h").count()
    return int((check["Trades_In_Last_Hour"] > 20).sum())


def _add(recs: list, severity: str, category: str, title: str, message: str, action: str, metric: str = ""):
    recs.append(dict(
        severity=severity, category=category, title=title,
        message=message, action=action, metric=metric,
    ))


# ─────────────────────────────────────────────────────────────
# Main computation
# ─────────────────────────────────────────────────────────────
def compute_ai_recommendations(df: pd.DataFrame, general: dict, streak_data: dict) -> dict:
    total_trades = general["total_trades"]
    win_rate = general["win_rate"]
    risk_reward_ratio = general["risk_reward_ratio"]
    net_pl = general["net_pl"]

    streak_summary = streak_data["streak_summary"]
    streak_df = streak_data["streak_df"]

    risk_data = compute_risk(df, win_rate, risk_reward_ratio, streak_summary, total_trades)
    mart_data = compute_martingale(df, streak_df, total_trades, win_rate, risk_reward_ratio)
    session_data = compute_session_stats(df, total_trades)
    pair_stats = compute_pair_stats(df)
    candle_stats, _ = compute_candle_stats(df)
    up_stats, down_stats = compute_direction_stats(df)

    revenge_count = int((streak_summary["Loss_Streak_Severity"] == "Revenge Trading").sum())
    extreme_count = int((streak_summary["Loss_Streak_Severity"] == "Extreme Level").sum())
    overtrading_count = _count_overtrading_windows(df)

    recs: list = []

    # ── 1. Overall profitability ───────────────────────────
    if net_pl < 0:
        _add(recs, "critical", "Profitability", "Account is net negative",
             f"Across {total_trades} trades your net P/L is ₹{net_pl}. The strategy is "
             f"currently losing money overall, regardless of any individual good streaks.",
             "Pause and review entry rules before risking more capital — a losing edge "
             "gets worse with size, not better.",
             metric=f"₹{net_pl}")
    elif win_rate < 50 and risk_reward_ratio < 1:
        _add(recs, "warning", "Profitability", "Edge looks fragile",
             f"Win rate is {win_rate}% and your average win is smaller than your average loss "
             f"(risk-reward ratio {risk_reward_ratio}). Profitability here depends on variance "
             f"holding in your favor.",
             "Look for setups with a higher payout ratio, or raise entry selectivity to lift "
             "the win rate above breakeven for this risk-reward.",
             metric=f"{win_rate}% WR / {risk_reward_ratio} RR")
    else:
        _add(recs, "positive", "Profitability", "Net profitable overall",
             f"Net P/L is ₹{net_pl} across {total_trades} trades with a {win_rate}% win rate.",
             "Keep tracking this — the priority now is protecting the edge with tighter risk "
             "controls, not chasing more trades.",
             metric=f"₹{net_pl}")

    # ── 2. Risk of ruin / drawdown ─────────────────────────
    ror = risk_data["risk_of_ruin"]
    if ror >= 50:
        _add(recs, "critical", "Risk", "Risk-of-ruin is dangerously high",
             f"The simplified risk-of-ruin heuristic is {ror}% given your current win rate and "
             f"risk-reward ratio. At this level a long losing streak could realistically wipe "
             f"the account.",
             "Cut stake size and/or improve risk-reward before scaling up trade frequency.",
             metric=f"{ror}%")
    elif ror >= 20:
        _add(recs, "warning", "Risk", "Risk-of-ruin is elevated",
             f"Risk-of-ruin sits at {ror}%. It's not critical yet, but it leaves little room "
             f"for a rough patch.",
             "Consider trimming stake size by 20–30% to bring this down.",
             metric=f"{ror}%")

    if risk_data["stake_cv"] >= 60:
        _add(recs, "warning", "Risk", "Stake sizing is highly inconsistent",
             f"Stake size varies by a coefficient of {risk_data['stake_cv']}% around the average "
             f"of ₹{risk_data['avg_stake']}. Large swings in bet size are usually driven by "
             f"chasing losses rather than a fixed plan.",
             "Switch to a fixed-percentage or fixed-unit stake per trade so one bad trade can't "
             "disproportionately affect the account.",
             metric=f"{risk_data['stake_cv']}% CV")

    if risk_data["avg_stake"] and risk_data["largest_single_loss"] >= risk_data["avg_stake"] * 3:
        _add(recs, "warning", "Risk", "At least one oversized single bet",
             f"Your largest single loss (₹{risk_data['largest_single_loss']}) is "
             f"{round(risk_data['largest_single_loss'] / risk_data['avg_stake'], 1)}x your average "
             f"stake of ₹{risk_data['avg_stake']}.",
             "Cap any single trade at a fixed multiple (e.g. 2x) of your base stake.",
             metric=f"₹{risk_data['largest_single_loss']}")

    # ── 3. Martingale dependency ───────────────────────────
    total_mart_trades = len(mart_data["martingale_steps_only"])
    pct_using_martingale = round((total_mart_trades / total_trades) * 100, 2) if total_trades else 0
    martingale_chains = mart_data["martingale_chains"]
    if not martingale_chains.empty:
        successful = int((martingale_chains["Outcome"] == "Successful Recovery").sum())
        failed = int((martingale_chains["Outcome"] == "Failed Recovery").sum())
        recovery_rate = round(successful / (successful + failed) * 100, 2) if (successful + failed) else 0
        net_martingale_result = round(
            martingale_chains["Win_Income"].sum() - martingale_chains["Loss_Amount"].sum(), 2
        )
        max_level = int(martingale_chains["Max_Level"].max())

        if recovery_rate < 50:
            _add(recs, "critical", "Martingale", "Martingale recovery is failing more than it works",
                 f"Of {successful + failed} martingale sequences, only {recovery_rate}% recovered "
                 f"successfully. Escalating stake after a loss is currently a net drag, not a fix.",
                 "Stop increasing stake size after a loss. Treat each trade independently with a "
                 "flat stake instead.",
                 metric=f"{recovery_rate}% recovery")
        elif pct_using_martingale >= 30:
            _add(recs, "warning", "Martingale", "Heavy reliance on martingale",
                 f"{pct_using_martingale}% of all trades are part of a martingale escalation "
                 f"(reaching as high as Level {max_level}). Even with a {recovery_rate}% recovery "
                 f"rate, this concentrates risk into a small number of sequences.",
                 "Set a hard cap on martingale depth (e.g. never go beyond Level 2-3) and size "
                 "the very first bet smaller to leave room for recovery.",
                 metric=f"{pct_using_martingale}% of trades")

        if net_martingale_result < 0 and net_pl > 0:
            _add(recs, "opportunity", "Martingale", "You'd be more profitable without martingale",
                 f"Martingale sequences are net negative (₹{net_martingale_result}) even though "
                 f"the account overall is profitable — your normal trading is carrying the account.",
                 "Removing martingale escalation entirely could raise net profit; consider trading "
                 "every entry with a flat stake.",
                 metric=f"₹{net_martingale_result}")

        if max_level >= 4:
            _add(recs, "critical", "Martingale", "Martingale chains are escalating too far",
                 f"At least one sequence reached Level {max_level}. Each extra level multiplies "
                 f"capital at risk for a single losing run.",
                 "Hard-stop any recovery chain at Level 2-3 and accept the loss beyond that point.",
                 metric=f"Level {max_level}")

    # ── 4. Behavior: revenge trading & overtrading ─────────
    if extreme_count > 0:
        _add(recs, "critical", "Behavior", "Extreme loss streaks detected",
             f"{extreme_count} loss streak(s) ran past 6 consecutive losses on a single pair.",
             "When 3-4 losses stack up in a row, step away from that pair for the session instead "
             "of continuing to trade through it.",
             metric=f"{extreme_count} streak(s)")
    elif revenge_count > 0:
        _add(recs, "warning", "Behavior", "Revenge-trading pattern detected",
             f"{revenge_count} loss streak(s) of 4-6 consecutive losses were found — a common "
             f"signature of trying to win back losses quickly.",
             "Build in a mandatory cooldown (e.g. 15-30 min) after 2-3 consecutive losses.",
             metric=f"{revenge_count} streak(s)")

    if overtrading_count > 0:
        _add(recs, "warning", "Behavior", "Overtrading windows detected",
             f"{overtrading_count} window(s) had more than 20 trades inside a single hour — a pace "
             f"that leaves little room for considered decisions.",
             "Set a per-hour or per-session trade cap and stop once it's hit, win or lose.",
             metric=f"{overtrading_count} window(s)")

    # ── 5. Sessions / time-of-day ───────────────────────────
    session_stats = session_data["session_stats"]
    eligible_sessions = session_stats[session_stats["Total_Trades"] >= MIN_SAMPLE]
    if not eligible_sessions.empty:
        worst_session = eligible_sessions.loc[eligible_sessions["Win_Rate"].idxmin()]
        best_session = eligible_sessions.loc[eligible_sessions["Win_Rate"].idxmax()]
        if worst_session["Win_Rate"] < 35:
            _add(recs, "warning", "Timing", f"Weak performance in the {worst_session['Session']} session",
                 f"Win rate drops to {worst_session['Win_Rate']}% during the {worst_session['Session']} "
                 f"session across {int(worst_session['Total_Trades'])} trades (net ₹{worst_session['Net']}).",
                 f"Avoid opening new trades during {worst_session['Session']}, or reduce stake size "
                 f"sharply if you do trade it.",
                 metric=f"{worst_session['Win_Rate']}% WR")
        if best_session["Win_Rate"] >= 55 and best_session["Session"] != worst_session["Session"]:
            _add(recs, "opportunity", "Timing", f"Strong edge in the {best_session['Session']} session",
                 f"Win rate is {best_session['Win_Rate']}% during {best_session['Session']} across "
                 f"{int(best_session['Total_Trades'])} trades (net ₹{best_session['Net']}).",
                 f"Concentrate more trading volume into {best_session['Session']} where your edge "
                 f"is strongest.",
                 metric=f"{best_session['Win_Rate']}% WR")

    weekday_stats = session_data["weekday_stats"]
    eligible_days = weekday_stats[weekday_stats["Total_Trades"] >= MIN_SAMPLE]
    if len(eligible_days) >= 2:
        wr_std = round(eligible_days["Win_Rate"].std(), 2)
        if wr_std >= 15:
            worst_day = eligible_days.loc[eligible_days["Net"].idxmin()]
            best_day = eligible_days.loc[eligible_days["Net"].idxmax()]
            _add(recs, "opportunity", "Timing", "Performance swings a lot by day of week",
                 f"Win rate varies by about {wr_std} points across days. {best_day['Weekday']} is "
                 f"strongest (net ₹{best_day['Net']}) while {worst_day['Weekday']} is weakest "
                 f"(net ₹{worst_day['Net']}).",
                 f"Consider trading lighter (or sitting out) on {worst_day['Weekday']}.",
                 metric=f"σ {wr_std} pts")

    # ── 6. Pairs ────────────────────────────────────────────
    eligible_pairs = pair_stats[pair_stats["Count"] >= MIN_SAMPLE]
    if not eligible_pairs.empty:
        worst_pair = eligible_pairs.loc[eligible_pairs["Net"].idxmin()]
        best_pair = eligible_pairs.loc[eligible_pairs["Net"].idxmax()]
        if worst_pair["Net"] < 0 and worst_pair["Pair"] != best_pair["Pair"]:
            _add(recs, "warning", "Pairs", f"{worst_pair['Pair']} is consistently losing",
                 f"{worst_pair['Pair']} is net ₹{round(worst_pair['Net'], 2)} across "
                 f"{int(worst_pair['Count'])} trades.",
                 f"Stop trading {worst_pair['Pair']}, or trade it only with a much smaller stake "
                 f"until you find an edge there.",
                 metric=f"₹{round(worst_pair['Net'], 2)}")
        if best_pair["Net"] > 0:
            _add(recs, "opportunity", "Pairs", f"{best_pair['Pair']} is your strongest pair",
                 f"{best_pair['Pair']} is net ₹{round(best_pair['Net'], 2)} across "
                 f"{int(best_pair['Count'])} trades — your best performer.",
                 f"Consider allocating more trades/capital to {best_pair['Pair']} relative to "
                 f"weaker pairs.",
                 metric=f"₹{round(best_pair['Net'], 2)}")

    # ── 7. Direction bias ───────────────────────────────────
    if up_stats["total"] >= MIN_SAMPLE and down_stats["total"] >= MIN_SAMPLE:
        gap = abs(up_stats["win_rate"] - down_stats["win_rate"])
        if gap >= 15:
            stronger = "UP" if up_stats["win_rate"] > down_stats["win_rate"] else "DOWN"
            stronger_stats = up_stats if stronger == "UP" else down_stats
            weaker = "DOWN" if stronger == "UP" else "UP"
            weaker_stats = down_stats if stronger == "UP" else up_stats
            _add(recs, "opportunity", "Direction", f"Clear directional bias toward {stronger}",
                 f"{stronger} trades win {stronger_stats['win_rate']}% of the time vs only "
                 f"{weaker_stats['win_rate']}% for {weaker} — a {round(gap, 1)} point gap.",
                 f"Be more selective on {weaker} entries, or require stronger confirmation before "
                 f"taking a {weaker} trade.",
                 metric=f"{round(gap, 1)} pt gap")

    # ── 8. Candle type (Doji caution, mirrors sessions page) ─
    doji_row = candle_stats[candle_stats["Candle_Type"] == "Doji"]
    if not doji_row.empty and doji_row.iloc[0]["Total_Trades"] >= MIN_SAMPLE:
        doji_wr = doji_row.iloc[0]["Win_Rate"]
        if doji_wr < 35:
            _add(recs, "warning", "Candles", "Doji candles are a weak spot",
                 f"Doji (indecision) candles win only {doji_wr}% of the time in your data, across "
                 f"{int(doji_row.iloc[0]['Total_Trades'])} trades.",
                 "Avoid entering trades when the most recent candle is a Doji.",
                 metric=f"{doji_wr}% WR")

    # ── Sort by severity, then group ───────────────────────
    recs.sort(key=lambda r: SEVERITY_ORDER[r["severity"]])

    # ── Health score (data-driven, 0-100 each) ─────────────
    def _clip(x):
        return float(np.clip(x, 0, 100))

    total_capital_risked = risk_data["total_capital_risked"] or 1
    pct_return = (net_pl / total_capital_risked) * 100
    profitability_score = _clip(50 + pct_return * 2)

    discipline_penalty = revenge_count * 8 + extreme_count * 15 + overtrading_count * 5
    discipline_score = _clip(100 - discipline_penalty)

    consistency_penalty = (eligible_days["Win_Rate"].std() if len(eligible_days) >= 2 else 0) * 1.5
    consistency_score = _clip(100 - (consistency_penalty if not pd.isna(consistency_penalty) else 0))

    risk_mgmt_penalty = (ror * 0.5) + (risk_data["stake_cv"] * 0.3)
    risk_mgmt_score = _clip(100 - risk_mgmt_penalty)

    psychology_penalty = revenge_count * 6 + extreme_count * 12 + pct_using_martingale * 0.4
    psychology_score = _clip(100 - psychology_penalty)

    health_breakdown = pd.DataFrame({
        "Category": ["Profitability", "Discipline", "Consistency", "Risk Management", "Psychology"],
        "Score": [
            round(profitability_score, 1), round(discipline_score, 1),
            round(consistency_score, 1), round(risk_mgmt_score, 1),
            round(psychology_score, 1),
        ],
    })
    overall_score = round(health_breakdown["Score"].mean(), 1)

    critical_count = sum(1 for r in recs if r["severity"] == "critical")
    warning_count = sum(1 for r in recs if r["severity"] == "warning")
    opportunity_count = sum(1 for r in recs if r["severity"] == "opportunity")
    positive_count = sum(1 for r in recs if r["severity"] == "positive")

    return dict(
        recommendations=recs,
        health_breakdown=health_breakdown,
        overall_score=overall_score,
        critical_count=critical_count,
        warning_count=warning_count,
        opportunity_count=opportunity_count,
        positive_count=positive_count,
        total_trades=total_trades,
    )


# ─────────────────────────────────────────────────────────────
# Render
# ─────────────────────────────────────────────────────────────
def _render_card(rec: dict, idx: int):
    style = SEVERITY_STYLE[rec["severity"]]
    metric_html = (
        f"<span style='float:right;font-size:13px;font-weight:800;color:{style['color']}'>"
        f"{rec['metric']}</span>" if rec["metric"] else ""
    )
    st.markdown(f"""
<div style="border:1px solid {style['color']};border-left:5px solid {style['color']};
            border-radius:10px;padding:14px 16px;background:{style['bg']};margin-bottom:12px">
  <div style="font-size:11px;font-weight:700;letter-spacing:0.5px;color:{style['color']};
              text-transform:uppercase;margin-bottom:4px">
    {style['icon']} {style['label']} · {rec['category']}{metric_html}
  </div>
  <div style="font-size:16px;font-weight:800;color:#f3f4f6;margin-bottom:6px">{rec['title']}</div>
  <div style="font-size:13.5px;color:#d1d5db;margin-bottom:8px;line-height:1.5">{rec['message']}</div>
  <div style="font-size:13px;color:{style['color']};font-weight:600">💡 {rec['action']}</div>
</div>""", unsafe_allow_html=True)


def render_ai_recommendations(data: dict):
    st.write("---")
    st.write("## 🤖 AI Recommendations")
    st.caption(
        "A rule-based engine that reads every other section of this dashboard (risk, martingale, "
        "streaks, sessions, pairs, candles, direction) and turns the numbers into plain-English, "
        "prioritized recommendations. Nothing here uses external data — only the trades you uploaded."
    )

    st.markdown("""
<div style="padding:14px 18px;border-radius:10px;background:#11203a;
            border-left:6px solid #3B82F6;margin-bottom:16px">
    <div style="color:#f3f4f6;font-size:18px;font-weight:800;line-height:1.4">
        Survival is more important than making profits.
    </div>
    <div style="color:#9ca3af;font-size:13px;margin-top:2px">
        Protect your capital. Trade another day.
    </div>
</div>
""", unsafe_allow_html=True)

    if data["total_trades"] < 30:
        st.info(
            f"⚠️ Only {data['total_trades']} trades available — treat these recommendations as "
            f"early signal, not statistical proof. More history will sharpen them."
        )

    # ── Health score gauge + breakdown ─────────────────────
    score = data["overall_score"]
    if score >= 75:
        gauge_color, verdict = "#34d399", "🟢 Strong — current habits are working"
    elif score >= 55:
        gauge_color, verdict = "#f97316", "🟡 Developing — a few fixable leaks"
    else:
        gauge_color, verdict = "#ef4444", "🔴 High-Risk — act on the critical items below"

    gc1, gc2 = st.columns([1, 1.4])
    with gc1:
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "/100", "font": {"size": 36}},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": gauge_color},
                "steps": [
                    {"range": [0, 55], "color": "#2a1414"},
                    {"range": [55, 75], "color": "#2a1d12"},
                    {"range": [75, 100], "color": "#0f2a22"},
                ],
            },
            title={"text": "Trading Health Score"},
        ))
        fig.update_layout(height=260, margin=dict(t=40, b=10, l=20, r=20))
        st.plotly_chart(fig, use_container_width=True)

    with gc2:
        st.write("#### Score Breakdown")
        st.dataframe(data["health_breakdown"], use_container_width=True, hide_index=True)
        st.markdown(f"**Verdict:** {verdict}")
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("🔴 Critical", data["critical_count"])
        sc2.metric("🟠 Warnings", data["warning_count"])
        sc3.metric("🔵 Opportunities", data["opportunity_count"])
        sc4.metric("🟢 Strengths", data["positive_count"])

    st.write("---")

    recs = data["recommendations"]
    if not recs:
        st.success("No notable issues or opportunities detected in the current data.")
        return

    tab_labels = ["📋 All"]
    groups = {"📋 All": recs}
    for sev in ["critical", "warning", "opportunity", "positive"]:
        sev_recs = [r for r in recs if r["severity"] == sev]
        if sev_recs:
            label = f"{SEVERITY_STYLE[sev]['icon']} {SEVERITY_STYLE[sev]['label']} ({len(sev_recs)})"
            tab_labels.append(label)
            groups[label] = sev_recs

    tabs = st.tabs(tab_labels)
    for tab, label in zip(tabs, tab_labels):
        with tab:
            for i, rec in enumerate(groups[label]):
                _render_card(rec, i)
