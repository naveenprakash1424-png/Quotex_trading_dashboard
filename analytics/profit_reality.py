"""
Profit Reality Check
─────────────────────
Breaks down how much of the trader's profit (and loss) actually came from
normal (non-martingale) trades vs. martingale-escalated trades.

Key questions answered:
  1. What % of NET profit came from normal trading?
  2. What % came from martingale?
  3. Is the overall P&L dependent on martingale to look good?
  4. What would P&L look like if martingale were removed?
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st
from utils.helpers import render_tip_banner
# ─────────────────────────────────────────────────────────────────
# Computation
# ─────────────────────────────────────────────────────────────────

def compute_profit_reality(df: pd.DataFrame, streak_df: pd.DataFrame) -> dict:
    """
    Classifies every trade as Normal or Martingale and computes
    profit/loss splits.
    """
    mart = df.sort_values(["Pair", "Open Time"]).reset_index(drop=True).copy()
    mart["Result"]       = np.where(mart["Income"] > 0, "Win", "Loss")
    mart["prev_amount"]  = mart.groupby("Pair")["Amount"].shift()
    mart["prev_result"]  = mart.groupby("Pair")["Result"].shift()

    # A trade is a Martingale Step if stake was raised after a loss
    mart["Is_Mart_Step"] = (
        (mart["prev_result"] == "Loss") & (mart["Amount"] > mart["prev_amount"])
    )
    mart["new_chain"]  = (~mart["Is_Mart_Step"]).astype(int)
    mart["chain_id"]   = mart.groupby("Pair")["new_chain"].cumsum()
    mart["Mart_Level"] = mart.groupby(["Pair", "chain_id"]).cumcount() + 1

    # Mark chains that ever escalated (level ≥ 2 anywhere in the chain)
    chain_max = mart.groupby(["Pair", "chain_id"])["Mart_Level"].transform("max")
    mart["Is_Martingale_Trade"] = chain_max >= 2

    # Segment
    normal = mart[~mart["Is_Martingale_Trade"]].copy()
    marto  = mart[ mart["Is_Martingale_Trade"]].copy()

    def _stats(g: pd.DataFrame, label: str) -> dict:
        total  = len(g)
        wins   = int((g["Result"] == "Win").sum())
        losses = int((g["Result"] == "Loss").sum())
        wr     = round(wins / total * 100, 2) if total else 0

        gross_profit = round(g.loc[g["Result"] == "Win",  "Income"].sum() -
                             g.loc[g["Result"] == "Win",  "Amount"].sum(), 2)
        gross_loss   = round(g.loc[g["Result"] == "Loss", "Amount"].sum(), 2)
        net          = round(gross_profit - gross_loss, 2)

        return dict(
            label=label, total=total, wins=wins, losses=losses,
            win_rate=wr, gross_profit=gross_profit,
            gross_loss=gross_loss, net=net,
        )

    normal_stats = _stats(normal, "Normal Trading")
    mart_stats   = _stats(marto,  "Martingale Trading")

    # Overall
    total_net = normal_stats["net"] + mart_stats["net"]

    def _pct(part, total):
        if total == 0:
            return 0.0
        return round(part / total * 100, 2)

    # Profit contribution
    total_gross_profit = normal_stats["gross_profit"] + mart_stats["gross_profit"]
    normal_profit_pct  = _pct(normal_stats["gross_profit"], total_gross_profit)
    mart_profit_pct    = _pct(mart_stats["gross_profit"],   total_gross_profit)

    # Loss contribution
    total_gross_loss  = normal_stats["gross_loss"] + mart_stats["gross_loss"]
    normal_loss_pct   = _pct(normal_stats["gross_loss"], total_gross_loss)
    mart_loss_pct     = _pct(mart_stats["gross_loss"],   total_gross_loss)

    # Dependence verdict
    if total_net <= 0:
        verdict = "losing"
        verdict_detail = (
            "Overall P&L is negative — neither strategy is profitable net."
        )
    elif mart_stats["net"] > 0 and normal_stats["net"] <= 0:
        verdict = "martingale_dependent"
        verdict_detail = (
            f"Without martingale your net would be ₹{normal_stats['net']:.2f}. "
            f"Martingale is carrying the entire account."
        )
    elif mart_stats["net"] < 0 and normal_stats["net"] > 0:
        verdict = "normal_dominant"
        verdict_detail = (
            f"Normal trading generated ₹{normal_stats['net']:.2f} profit, "
            f"but martingale cost ₹{abs(mart_stats['net']):.2f}."
        )
    elif mart_profit_pct > 60:
        verdict = "martingale_heavy"
        verdict_detail = (
            f"{mart_profit_pct}% of gross profit came from martingale chains. "
            f"Normal trading contributed only {normal_profit_pct}%."
        )
    else:
        verdict = "balanced"
        verdict_detail = (
            f"Normal trading ({normal_profit_pct}%) and martingale "
            f"({mart_profit_pct}%) both contribute meaningfully."
        )

    # Trade-by-trade for export
    mart["Trade_Type"] = np.where(mart["Is_Martingale_Trade"], "Martingale", "Normal")
    mart["Gross_PL"]   = np.where(
        mart["Result"] == "Win",
        mart["Income"] - mart["Amount"],
        -mart["Amount"],
    )

    return dict(
        trade_df=mart,
        normal_stats=normal_stats,
        mart_stats=mart_stats,
        total_net=total_net,
        total_gross_profit=total_gross_profit,
        total_gross_loss=total_gross_loss,
        normal_profit_pct=normal_profit_pct,
        mart_profit_pct=mart_profit_pct,
        normal_loss_pct=normal_loss_pct,
        mart_loss_pct=mart_loss_pct,
        verdict=verdict,
        verdict_detail=verdict_detail,
    )


# ─────────────────────────────────────────────────────────────────
# Render
# ─────────────────────────────────────────────────────────────────

def render_profit_reality(data: dict):
    render_tip_banner(
        '🌍 Around <span style="color:#fb923c;font-size:18px;font-weight:800">40–50 Million</span> '
        'traders worldwide consistently follow the '
        '<span style="color:#34d399;font-weight:800">1–2% Risk Per Trade</span> golden rule.',
        accent="#8B5CF6",
    )

    ns   = data["normal_stats"]
    ms   = data["mart_stats"]
    tn   = data["total_net"]

    # ── Verdict banner ──────────────────────────────────────────
    verdict = data["verdict"]
    if verdict == "martingale_dependent":
        st.error(f"🚨 **Martingale Dependent** — {data['verdict_detail']}")
    elif verdict == "martingale_heavy":
        st.warning(f"⚠️ **Martingale Heavy** — {data['verdict_detail']}")
    elif verdict == "normal_dominant":
        st.success(f"✅ **Normal Trading Dominant** — {data['verdict_detail']}")
    elif verdict == "losing":
        st.error(f"📉 **Overall Losing** — {data['verdict_detail']}")
    else:
        st.info(f"⚖️ **Balanced** — {data['verdict_detail']}")

    st.write("---")

    # ── 1. Side-by-side metrics ──────────────────────────────────
    st.write("### 1️⃣ Normal vs Martingale — At a Glance")

    col_h, col_n, col_m = st.columns([1.2, 2, 2])
    col_h.markdown("**Metric**")
    col_n.markdown("**🟢 Normal Trading**")
    col_m.markdown("**🔴 Martingale Trading**")

    rows = [
        ("Total Trades",    ns["total"],       ms["total"]),
        ("Wins",            ns["wins"],         ms["wins"]),
        ("Losses",          ns["losses"],       ms["losses"]),
        ("Win Rate",        f"{ns['win_rate']}%", f"{ms['win_rate']}%"),
        ("Gross Profit",    f"₹{ns['gross_profit']:.2f}", f"₹{ms['gross_profit']:.2f}"),
        ("Gross Loss",      f"₹{ns['gross_loss']:.2f}",   f"₹{ms['gross_loss']:.2f}"),
        ("Net P&L",         f"₹{ns['net']:.2f}",          f"₹{ms['net']:.2f}"),
    ]
    for label, nv, mv in rows:
        c1, c2, c3 = st.columns([1.2, 2, 2])
        c1.write(label)
        c2.write(str(nv))
        c3.write(str(mv))

    st.write("---")

    # ── 2. Profit source breakdown ───────────────────────────────
    st.write("### 2️⃣ Where Did the Profit Come From?")

    p1, p2, p3 = st.columns(3)
    p1.metric("Total Gross Profit", f"₹{data['total_gross_profit']:.2f}")
    p2.metric(
        "From Normal Trading",
        f"₹{ns['gross_profit']:.2f}",
        delta=f"{data['normal_profit_pct']}%",
    )
    p3.metric(
        "From Martingale",
        f"₹{ms['gross_profit']:.2f}",
        delta=f"{data['mart_profit_pct']}%",
    )

    # Visual bar
    npp = data["normal_profit_pct"]
    mpp = data["mart_profit_pct"]
    st.write("**Profit Contribution Bar**")
    bar_html = f"""
    <div style="display:flex;height:28px;border-radius:6px;overflow:hidden;margin-bottom:6px">
      <div style="width:{npp}%;background:#22c55e;display:flex;align-items:center;
                  justify-content:center;color:white;font-size:13px;font-weight:600">
        {npp}% Normal
      </div>
      <div style="width:{mpp}%;background:#ef4444;display:flex;align-items:center;
                  justify-content:center;color:white;font-size:13px;font-weight:600">
        {mpp}% Mart.
      </div>
    </div>
    """
    st.markdown(bar_html, unsafe_allow_html=True)

    st.write("---")

    # ── 3. Loss source breakdown ──────────────────────────────────
    st.write("### 3️⃣ Where Did the Losses Come From?")

    l1, l2, l3 = st.columns(3)
    l1.metric("Total Gross Loss", f"₹{data['total_gross_loss']:.2f}")
    l2.metric(
        "From Normal Trading",
        f"₹{ns['gross_loss']:.2f}",
        delta=f"{data['normal_loss_pct']}%",
    )
    l3.metric(
        "From Martingale",
        f"₹{ms['gross_loss']:.2f}",
        delta=f"{data['mart_loss_pct']}%",
    )

    nlp = data["normal_loss_pct"]
    mlp = data["mart_loss_pct"]
    st.write("**Loss Contribution Bar**")
    loss_bar = f"""
    <div style="display:flex;height:28px;border-radius:6px;overflow:hidden;margin-bottom:6px">
      <div style="width:{nlp}%;background:#f97316;display:flex;align-items:center;
                  justify-content:center;color:white;font-size:13px;font-weight:600">
        {nlp}% Normal
      </div>
      <div style="width:{mlp}%;background:#7c3aed;display:flex;align-items:center;
                  justify-content:center;color:white;font-size:13px;font-weight:600">
        {mlp}% Mart.
      </div>
    </div>
    """
    st.markdown(loss_bar, unsafe_allow_html=True)

    st.write("---")

    # ── 4. Hypothetical: what if no martingale? ──────────────────
    st.write("### 4️⃣ Hypothetical: What If You Never Used Martingale?")
    delta_label = f"{'▲' if ns['net'] >= tn else '▼'} ₹{abs(ns['net'] - tn):.2f} vs actual"

    h1, h2, h3 = st.columns(3)
    h1.metric("Actual Net P&L",          f"₹{tn:.2f}")
    h2.metric("P&L Without Martingale",  f"₹{ns['net']:.2f}", delta=delta_label)
    h3.metric("Martingale Net Impact",   f"₹{ms['net']:.2f}",
              delta="positive" if ms["net"] >= 0 else "negative")

    if ns["net"] < 0 and tn > 0:
        st.error(
            "❗ Without martingale your account would be **negative**. "
            "You are relying on martingale to stay profitable."
        )
    elif ns["net"] > 0 and ms["net"] < 0:
        st.warning(
            "⚠️ Martingale is **dragging down** your otherwise profitable normal trading."
        )
    elif ns["net"] > 0 and ms["net"] >= 0:
        st.success("✅ Both strategies contribute positively.")

    st.write("---")

    # ── 5. Summary table ─────────────────────────────────────────
    st.write("### 5️⃣ Summary Table")
    summary_df = pd.DataFrame([
        {
            "Category":          "Normal Trading",
            "Trades":            ns["total"],
            "Win Rate %":        ns["win_rate"],
            "Gross Profit ₹":    ns["gross_profit"],
            "Gross Loss ₹":      ns["gross_loss"],
            "Net P&L ₹":         ns["net"],
            "% of Total Profit": data["normal_profit_pct"],
            "% of Total Loss":   data["normal_loss_pct"],
        },
        {
            "Category":          "Martingale Trading",
            "Trades":            ms["total"],
            "Win Rate %":        ms["win_rate"],
            "Gross Profit ₹":    ms["gross_profit"],
            "Gross Loss ₹":      ms["gross_loss"],
            "Net P&L ₹":         ms["net"],
            "% of Total Profit": data["mart_profit_pct"],
            "% of Total Loss":   data["mart_loss_pct"],
        },
    ])
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    # ── Export ───────────────────────────────────────────────────
    from utils.export_helpers import export_section
    trade_export = data["trade_df"][[
        "ID", "Pair", "Open Time", "Close Time", "Amount",
        "Income", "Result", "Trade_Type", "Mart_Level", "Gross_PL",
    ]].copy()
    export_section(
        trade_export,
        "profit_reality",
        extra_dicts={"Summary": summary_df.to_dict(orient="records")},
    )
