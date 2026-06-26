"""
Amount-wise Performance + Capital Risk / Washout Analysis
──────────────────────────────────────────────────────────
Radio-button selector for each unique stake amount.
Capital input → per-amount risk %, risk multiplier vs base, washout trade count.
"""
from __future__ import annotations

import pandas as pd
import numpy as np
import streamlit as st
from utils.helpers import render_tip_banner


# ─────────────────────────────────────────────────────────────
# Computation
# ─────────────────────────────────────────────────────────────

def compute_amount_stats(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["Result"]      = np.where(df["Income"] > 0, "Win", "Loss")
    df["Gross_PL"]    = np.where(df["Result"] == "Win", df["Income"] - df["Amount"], -df["Amount"])
    df["Profit_Only"] = np.where(df["Result"] == "Win", df["Income"] - df["Amount"], 0)
    df["Loss_Only"]   = np.where(df["Result"] == "Loss", df["Amount"], 0)

    def _stats(g: pd.DataFrame) -> dict:
        total        = len(g)
        wins         = int((g["Result"] == "Win").sum())
        losses       = int((g["Result"] == "Loss").sum())
        win_rate     = round(wins / total * 100, 2) if total else 0
        gross_profit = round(g["Profit_Only"].sum(), 2)
        gross_loss   = round(g["Loss_Only"].sum(), 2)
        net          = round(gross_profit - gross_loss, 2)
        avg_stake    = round(g["Amount"].mean(), 2)
        avg_profit   = round(g.loc[g["Result"] == "Win",  "Profit_Only"].mean(), 2) if wins   else 0
        avg_loss_val = round(g.loc[g["Result"] == "Loss", "Loss_Only"].mean(),   2) if losses else 0
        payout_ratio = round(avg_profit / avg_stake, 2) if avg_stake else 0
        return dict(
            total=total, wins=wins, losses=losses, win_rate=win_rate,
            gross_profit=gross_profit, gross_loss=gross_loss, net=net,
            avg_stake=avg_stake, avg_profit=avg_profit,
            avg_loss=avg_loss_val, payout_ratio=payout_ratio,
        )

    amounts_sorted = sorted(df["Amount"].unique())
    per_amount = {amt: _stats(df[df["Amount"] == amt]) for amt in amounts_sorted}
    all_stats  = _stats(df)

    rows = []
    for amt, s in per_amount.items():
        rows.append({
            "Amount (₹)":     amt,
            "Trades":         s["total"],
            "Wins":           s["wins"],
            "Losses":         s["losses"],
            "Win Rate %":     s["win_rate"],
            "Gross Profit ₹": s["gross_profit"],
            "Gross Loss ₹":   s["gross_loss"],
            "Net P&L ₹":      s["net"],
            "Avg Profit ₹":   s["avg_profit"],
            "Avg Loss ₹":     s["avg_loss"],
            "Payout Ratio":   s["payout_ratio"],
        })
    summary_df = pd.DataFrame(rows)

    return dict(df=df, amounts=amounts_sorted,
                per_amount=per_amount, all_stats=all_stats, summary_df=summary_df)


def _risk_color(pct: float) -> str:
    if pct >= 20:  return "#dc2626"   # red
    if pct >= 10:  return "#f97316"   # orange
    if pct >= 5:   return "#eab308"   # yellow
    return "#22c55e"                  # green

def _risk_label(pct: float) -> str:
    if pct >= 20:  return "🔴 EXTREME"
    if pct >= 10:  return "🟠 HIGH"
    if pct >= 5:   return "🟡 MODERATE"
    return "🟢 LOW"

def _washout_bar(used_pct: float, label: str, color: str):
    used_pct = min(used_pct, 100)
    free_pct = max(100 - used_pct, 0)
    st.markdown(f"""
<div style="margin-bottom:4px;font-size:13px;color:#9ca3af">{label}</div>
<div style="display:flex;height:26px;border-radius:5px;overflow:hidden;margin-bottom:12px;background:#374151">
  <div style="width:{used_pct:.1f}%;background:{color};display:flex;align-items:center;
              justify-content:center;color:white;font-size:12px;font-weight:700;white-space:nowrap;padding:0 6px">
    {"" if used_pct < 8 else f"{used_pct:.1f}% of capital"}
  </div>
  <div style="width:{free_pct:.1f}%;display:flex;align-items:center;
              justify-content:center;color:#9ca3af;font-size:12px;padding:0 6px">
    {"" if free_pct < 8 else f"{free_pct:.1f}% safe"}
  </div>
</div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Render
# ─────────────────────────────────────────────────────────────

def render_amount_analysis(data: dict):
    render_tip_banner(
        "Survival is more important than making profits.",
        accent="#2196F3",
        subtitle="Protect your capital. Trade another day.",
    )

    amounts    = data["amounts"]
    per_amount = data["per_amount"]
    all_stats  = data["all_stats"]
    df         = data["df"]
    base_amt   = amounts[0]   # smallest stake = reference (1x)

    # ── Capital input ────────────────────────────────────────
    st.write("### 💼 Enter Your Trading Capital")
    capital = st.number_input(
        "Total Capital (₹)",
        min_value=100,
        max_value=10_000_000,
        value=10_000,
        step=500,
        help="Your full account balance. Used to calculate % risk per trade and washout point.",
    )
    st.write("---")

    # ── Radio selector ───────────────────────────────────────
    st.write("### 🎛️ Select a Stake Amount to Analyse")
    radio_labels = [f"₹{int(a) if a == int(a) else a}" for a in amounts]
    selected_label = st.radio(
        "Stake Amount", options=radio_labels, horizontal=True, label_visibility="collapsed",
    )
    selected_amt = amounts[radio_labels.index(selected_label)]
    sel          = per_amount[selected_amt]

    st.write("---")

    # ── 1. Risk Profile for selected amount ──────────────────
    risk_pct        = round(selected_amt / capital * 100, 2)
    risk_multiplier = round(selected_amt / base_amt, 2)
    washout_trades  = int(capital // selected_amt)   # consecutive losses to zero
    total_loss_exposure = round(sel["losses"] * selected_amt, 2)
    washout_pct_used = round(total_loss_exposure / capital * 100, 2)

    st.write(f"### 1️⃣  Risk Profile — {selected_label} per Trade")

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Capital at Risk per Trade",  f"{risk_pct}%",
              delta=_risk_label(risk_pct), delta_color="off")
    r2.metric("Risk vs Base (₹{:.0f})".format(base_amt),
              f"{risk_multiplier}×",
              delta=f"₹{selected_amt} vs ₹{int(base_amt)}", delta_color="off")
    r3.metric("Trades to Washout",  f"{washout_trades} losses in a row",
              delta="consecutive losses to ₹0", delta_color="off")
    r4.metric("Total Loss Exposure (hist.)",
              f"₹{total_loss_exposure}",
              delta=f"{washout_pct_used}% of capital burned by {sel['losses']} losses",
              delta_color="off")

    _washout_bar(risk_pct,        f"Single trade risk ({selected_label})", _risk_color(risk_pct))
    _washout_bar(washout_pct_used, f"Historical loss damage from {sel['losses']} losing {selected_label} trades",
                 _risk_color(washout_pct_used))

    if washout_pct_used >= 100:
        st.error(f"🚨 Your {sel['losses']} losing {selected_label} trades **already exceed your capital** (₹{total_loss_exposure} lost vs ₹{capital} capital).")
    elif washout_pct_used >= 50:
        st.warning(f"⚠️ Losses from {selected_label} trades alone wiped **{washout_pct_used}%** of your capital.")

    st.write("---")

    # ── 2. All amounts side-by-side risk table ───────────────
    st.write("### 2️⃣  Risk Comparison — Every Amount vs Your Capital")

    risk_rows = []
    for amt in amounts:
        s        = per_amount[amt]
        lbl      = f"₹{int(amt) if amt == int(amt) else amt}"
        rp       = round(amt / capital * 100, 2)
        rm       = round(amt / base_amt, 2)
        wt       = int(capital // amt)
        tl       = round(s["losses"] * amt, 2)
        wp       = round(tl / capital * 100, 2)
        risk_rows.append({
            "Amount":                lbl,
            "Risk % per Trade":      f"{rp}%",
            "Risk Level":            _risk_label(rp),
            "Risk Multiplier":       f"{rm}×",
            "Consecutive Losses → ₹0": wt,
            "Total Historical Loss ₹": tl,
            "Capital Burned %":      f"{wp}%",
            "Verdict":               "🔴 DANGER" if wp >= 50 else ("🟠 WARNING" if wp >= 25 else "🟢 OK"),
        })
    risk_df = pd.DataFrame(risk_rows)
    st.dataframe(risk_df, use_container_width=True, hide_index=True)

    # Visual washout bars for ALL amounts
    st.write("**Capital Burn by Amount — Historical Losses**")
    for amt in amounts:
        s   = per_amount[amt]
        lbl = f"₹{int(amt) if amt == int(amt) else amt}"
        tl  = round(s["losses"] * amt, 2)
        wp  = round(tl / capital * 100, 2)
        _washout_bar(min(wp, 100), f"{lbl}  ({s['losses']} losses × {lbl} = ₹{tl})", _risk_color(wp))

    st.write("---")

    # ── 3. Deep Dive — selected amount P&L ──────────────────
    st.write(f"### 3️⃣  {selected_label} Trades — P&L Detail")

    others_df     = df[df["Amount"] != selected_amt]
    others_wins   = int((others_df["Result"] == "Win").sum())
    others_total  = len(others_df)
    others_losses = int((others_df["Result"] == "Loss").sum())
    others_wr     = round(others_wins / others_total * 100, 2) if others_total else 0
    others_gp     = round(others_df["Profit_Only"].sum(), 2)
    others_gl     = round(others_df["Loss_Only"].sum(), 2)
    others_net    = round(others_gp - others_gl, 2)
    others_avg_p  = round(others_df.loc[others_df["Result"] == "Win",  "Profit_Only"].mean(), 2) if others_wins   else 0
    others_avg_l  = round(others_df.loc[others_df["Result"] == "Loss", "Loss_Only"].mean(),   2) if others_losses else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Trades", sel["total"])
    c2.metric("Wins",         sel["wins"])
    c3.metric("Losses",       sel["losses"])
    c4.metric("Win Rate",     f"{sel['win_rate']}%")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Gross Profit", f"₹{sel['gross_profit']:.2f}")
    c6.metric("Gross Loss",   f"₹{sel['gross_loss']:.2f}")
    c7.metric("Net P&L",      f"₹{sel['net']:.2f}")
    c8.metric("Payout Ratio", sel["payout_ratio"])

    st.write("---")

    # ── 4. Comparison table ──────────────────────────────────
    st.write(f"### 4️⃣  {selected_label} vs All Others vs Overall")

    cmp = {
        "Metric": ["Trades", "Wins", "Losses", "Win Rate %",
                   "Gross Profit ₹", "Gross Loss ₹", "Net P&L ₹",
                   "Risk % per Trade", "Trades to Washout"],
        f"{selected_label} (Selected)": [
            sel["total"], sel["wins"], sel["losses"], f"{sel['win_rate']}%",
            f"₹{sel['gross_profit']:.2f}", f"₹{sel['gross_loss']:.2f}", f"₹{sel['net']:.2f}",
            f"{round(selected_amt/capital*100,2)}%", int(capital//selected_amt),
        ],
        "All Others Combined": [
            others_total, others_wins, others_losses, f"{others_wr}%",
            f"₹{others_gp:.2f}", f"₹{others_gl:.2f}", f"₹{others_net:.2f}",
            "mixed", "—",
        ],
        "Overall": [
            all_stats["total"], all_stats["wins"], all_stats["losses"],
            f"{all_stats['win_rate']}%",
            f"₹{all_stats['gross_profit']:.2f}", f"₹{all_stats['gross_loss']:.2f}",
            f"₹{all_stats['net']:.2f}", "—", "—",
        ],
    }
    st.dataframe(pd.DataFrame(cmp), use_container_width=True, hide_index=True)

    st.write("---")

    # ── 5. Profit & loss share bars ──────────────────────────
    st.write("### 5️⃣  Profit & Loss Share vs Others")

    total_gp = sel["gross_profit"] + others_gp
    total_gl = sel["gross_loss"]   + others_gl

    if total_gp > 0:
        sel_pp = round(sel["gross_profit"] / total_gp * 100, 1)
        st.write(f"**Profit Share** — {selected_label} → **{sel_pp}%** of total gross profit")
        st.markdown(f"""
<div style="display:flex;height:28px;border-radius:5px;overflow:hidden;margin-bottom:10px">
  <div style="width:{sel_pp}%;background:#22c55e;display:flex;align-items:center;
              justify-content:center;color:white;font-size:13px;font-weight:700">
    {selected_label} {sel_pp}%
  </div>
  <div style="width:{100-sel_pp}%;background:#86efac;display:flex;align-items:center;
              justify-content:center;color:#166534;font-size:13px;font-weight:700">
    Others {100-sel_pp}%
  </div>
</div>""", unsafe_allow_html=True)

    if total_gl > 0:
        sel_lp = round(sel["gross_loss"] / total_gl * 100, 1)
        st.write(f"**Loss Share** — {selected_label} → **{sel_lp}%** of total gross loss")
        st.markdown(f"""
<div style="display:flex;height:28px;border-radius:5px;overflow:hidden;margin-bottom:10px">
  <div style="width:{sel_lp}%;background:#ef4444;display:flex;align-items:center;
              justify-content:center;color:white;font-size:13px;font-weight:700">
    {selected_label} {sel_lp}%
  </div>
  <div style="width:{100-sel_lp}%;background:#fca5a5;display:flex;align-items:center;
              justify-content:center;color:#7f1d1d;font-size:13px;font-weight:700">
    Others {100-sel_lp}%
  </div>
</div>""", unsafe_allow_html=True)

    st.write("---")

    # ── 6. Every other amount vs selected ───────────────────
    st.write(f"### 6️⃣  Every Amount Compared to {selected_label}")
    other_amounts = [a for a in amounts if a != selected_amt]
    if other_amounts:
        rows = []
        for a in other_amounts:
            s        = per_amount[a]
            lbl      = f"₹{int(a) if a == int(a) else a}"
            wr_diff  = round(s["win_rate"] - sel["win_rate"], 2)
            net_diff = round(s["net"] - sel["net"], 2)
            rp       = round(a / capital * 100, 2)
            rm       = round(a / base_amt, 2)
            rows.append({
                "Amount":          lbl,
                "Trades":          s["total"],
                "Win Rate %":      s["win_rate"],
                "WR vs Selected":  f"{'▲' if wr_diff >= 0 else '▼'} {abs(wr_diff)}%",
                "Net P&L ₹":       s["net"],
                "Net vs Selected": f"{'▲' if net_diff >= 0 else '▼'} ₹{abs(net_diff):.2f}",
                "Risk % per Trade":f"{rp}%",
                "Risk Multiplier": f"{rm}×",
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.write("---")

    # ── 7. Full summary ──────────────────────────────────────
    st.write("### 7️⃣  Full Summary — All Amounts")
    st.dataframe(data["summary_df"], use_container_width=True, hide_index=True)

    st.write("---")

    # ── 8. Reality Check — consecutive losses to zero ────────
    st.write("### 8️⃣  ⚠️ Reality Check — Consecutive Losses to Account Zero")
    st.caption(
        f"Your capital: ₹{capital:,.0f}. "
        "This section ignores profit/loss history — it purely asks: "
        "if you hit a losing streak, how many back-to-back losses wipe you out?"
    )

    reality_rows = []
    for amt in amounts:
        lbl           = f"₹{int(amt) if amt == int(amt) else amt}"
        consec_losses = int(capital // amt)          # floor division = full losses before zero
        remainder     = round(capital % amt, 2)      # leftover capital after those losses
        risk_per      = round(amt / capital * 100, 2)
        reality_rows.append({
            "_amt":                  amt,
            "Stake Amount":          lbl,
            "% of Capital per Trade": f"{risk_per}%",
            "Consecutive Losses → ₹0": consec_losses,
            "Remaining After Wipeout": f"₹{remainder:.2f}",
            "Risk Level":            _risk_label(risk_per),
        })
    reality_df = pd.DataFrame(reality_rows)

    # Colour-coded card grid — one card per amount
    best_amt_row  = max(reality_rows, key=lambda r: r["_amt"] == int(r["_amt"]) and True,
                        default=reality_rows[0])   # placeholder; real best below
    safest_row    = max(reality_rows, key=lambda r: r["Consecutive Losses → ₹0"])
    riskiest_row  = min(reality_rows, key=lambda r: r["Consecutive Losses → ₹0"])

    cols = st.columns(len(amounts))
    for i, row in enumerate(reality_rows):
        amt        = row["_amt"]
        lbl        = row["Stake Amount"]
        consec     = row["Consecutive Losses → ₹0"]
        rp         = row["% of Capital per Trade"]
        rl         = row["Risk Level"]
        is_safest  = (consec == safest_row["Consecutive Losses → ₹0"])
        is_worst   = (consec == riskiest_row["Consecutive Losses → ₹0"])
        border_col = "#22c55e" if is_safest else ("#ef4444" if is_worst else "#6b7280")
        badge      = "🏆 SAFEST" if is_safest else ("💀 RISKIEST" if is_worst else "")

        cols[i].markdown(f"""
<div style="border:2px solid {border_col};border-radius:10px;padding:14px 10px;
            text-align:center;margin-bottom:8px;background:#1f2937">
  <div style="font-size:11px;color:#9ca3af;margin-bottom:4px">{badge}</div>
  <div style="font-size:20px;font-weight:800;color:{border_col}">{lbl}</div>
  <div style="font-size:12px;color:#9ca3af;margin:4px 0">per trade</div>
  <div style="font-size:28px;font-weight:900;color:white;line-height:1.1">{consec}</div>
  <div style="font-size:11px;color:#9ca3af">consecutive losses</div>
  <div style="font-size:11px;color:#9ca3af">to wipe ₹{capital:,.0f}</div>
  <div style="margin-top:8px;font-size:12px;color:{border_col};font-weight:700">{rp} risk/trade</div>
  <div style="font-size:11px;margin-top:2px">{rl}</div>
</div>""", unsafe_allow_html=True)

    # Table version
    display_reality = reality_df.drop(columns=["_amt"])
    st.dataframe(display_reality, use_container_width=True, hide_index=True)

    # Visual bar — consecutive losses (longer bar = safer)
    st.write("**Consecutive Losses Buffer** — longer bar = more protection")
    max_consec = safest_row["Consecutive Losses → ₹0"]
    for row in reality_rows:
        amt      = row["_amt"]
        lbl      = row["Stake Amount"]
        consec   = row["Consecutive Losses → ₹0"]
        bar_pct  = round(consec / max_consec * 100, 1) if max_consec else 0
        rp       = row["% of Capital per Trade"]
        color    = _risk_color(amt / capital * 100)
        st.markdown(f"""
<div style="margin-bottom:4px;font-size:13px;color:#d1d5db">
  {lbl} — <b style="color:white">{consec} consecutive losses</b> before wipeout &nbsp;
  <span style="color:{color};font-size:12px">({rp} per trade)</span>
</div>
<div style="display:flex;height:24px;border-radius:5px;overflow:hidden;margin-bottom:10px;background:#374151">
  <div style="width:{bar_pct}%;background:{color};display:flex;align-items:center;
              padding-left:8px;color:white;font-size:12px;font-weight:700;white-space:nowrap">
    {consec} losses
  </div>
</div>""", unsafe_allow_html=True)

    st.write("---")

    # ── 9. Recommendation ────────────────────────────────────
    st.write("### 9️⃣  ✅ Recommendation")

    safest_amt      = safest_row["_amt"]
    safest_lbl      = safest_row["Stake Amount"]
    safest_consec   = safest_row["Consecutive Losses → ₹0"]
    safest_risk_pct = round(safest_amt / capital * 100, 2)

    riskiest_amt      = riskiest_row["_amt"]
    riskiest_lbl      = riskiest_row["Stake Amount"]
    riskiest_consec   = riskiest_row["Consecutive Losses → ₹0"]
    riskiest_risk_pct = round(riskiest_amt / capital * 100, 2)

    # Best amount = highest consecutive losses = smallest stake
    st.success(f"""
**🏆 Best Amount for Your ₹{capital:,.0f} Capital → {safest_lbl}**

- A single {safest_lbl} trade risks only **{safest_risk_pct}%** of your capital.
- You can absorb **{safest_consec} consecutive losing trades** before your account hits ₹0.
- This gives you the maximum buffer to survive bad streaks and trade another day.
""")

    if riskiest_amt != safest_amt:
        st.error(f"""
**💀 Most Dangerous Amount → {riskiest_lbl}**

- A single {riskiest_lbl} trade risks **{riskiest_risk_pct}%** of your capital.
- Only **{riskiest_consec} consecutive losses** wipe your entire ₹{capital:,.0f} account.
- {"That means just " + str(riskiest_consec) + " bad trades in a row = game over." if riskiest_consec <= 10 else f"A streak of {riskiest_consec} losses — which is very possible — ends your account."}
""")

    # Amount-by-amount ranking
    st.write("**Ranking — Safest to Riskiest (for your capital)**")
    ranked = sorted(reality_rows, key=lambda r: r["Consecutive Losses → ₹0"], reverse=True)
    rank_rows = []
    for rank, row in enumerate(ranked, 1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"#{rank}")
        verdict = (
            "✅ Best choice — maximum safety buffer"        if rank == 1 else
            "⚠️ Acceptable — moderate risk"                if rank == 2 else
            "🟠 High risk — avoid unless confident"         if rank == len(ranked) - 1 else
            "🔴 Very high risk — account at serious danger" if rank == len(ranked) else
            "🟡 Moderate risk"
        )
        rank_rows.append({
            "Rank":                    f"{medal} #{rank}",
            "Stake Amount":            row["Stake Amount"],
            "Consecutive Losses → ₹0": row["Consecutive Losses → ₹0"],
            "% Risk per Trade":        row["% of Capital per Trade"],
            "Verdict":                 verdict,
        })
    st.dataframe(pd.DataFrame(rank_rows), use_container_width=True, hide_index=True)

    # Rule of thumb callout
    st.info(
        "📌 **Golden Rule:** Professional traders risk **1–2% of capital per trade** maximum. "
        f"For your ₹{capital:,.0f} capital, that means **₹{int(capital*0.01)}–₹{int(capital*0.02)} per trade**. "
        f"The closest amount you've used to this rule: "
        f"**₹{int(min(amounts, key=lambda a: abs(a - capital*0.02)))}**."
    )

    from utils.export_helpers import export_section
    export_section(
        data["summary_df"], "amount_analysis",
        extra_dicts={
            "Risk Table":    risk_df.to_dict(orient="records"),
            "Reality Check": display_reality.to_dict(orient="records"),
            "Ranking":       pd.DataFrame(rank_rows).to_dict(orient="records"),
        },
    )
