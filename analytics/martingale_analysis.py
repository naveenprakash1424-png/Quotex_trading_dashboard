import streamlit as st
import pandas as pd
import numpy as np
from charts.martingale_charts import render_martingale_charts
from utils.helpers import render_tip_banner



def compute_martingale(df: pd.DataFrame, streak_df: pd.DataFrame, total_trades: int, win_rate: float, risk_reward_ratio: float) -> dict:
    mart_df = df.sort_values(["Pair", "Open Time"]).reset_index(drop=True).copy()
    mart_df["Result"] = np.where(mart_df["Income"] > 0, "Win", "Loss")
    mart_df["prev_amount"] = mart_df.groupby("Pair")["Amount"].shift()
    mart_df["prev_result"] = mart_df.groupby("Pair")["Result"].shift()

    mart_df["Is_Martingale_Step"] = (
        (mart_df["prev_result"] == "Loss") & (mart_df["Amount"] > mart_df["prev_amount"])
    )
    mart_df["new_chain"] = (~mart_df["Is_Martingale_Step"]).astype(int)
    mart_df["chain_id"] = mart_df.groupby("Pair")["new_chain"].cumsum()
    mart_df["Martingale_Level"] = mart_df.groupby(["Pair", "chain_id"]).cumcount() + 1
    mart_df["Level_Label"] = np.where(
        mart_df["Martingale_Level"] >= 4, "Level 4+",
        "Level " + mart_df["Martingale_Level"].astype(str),
    )

    streak_pos = streak_df.sort_values(["Pair", "Open Time"]).copy()
    streak_pos["Loss_Position_In_Streak"] = streak_pos.groupby(["Pair", "streak_id"]).cumcount() + 1
    mart_df = mart_df.merge(
        streak_pos[["ID", "Loss_Position_In_Streak", "Is_Revenge_Trading", "Loss_Streak_Severity"]],
        on="ID",
        how="left",
    )

    def _chain_agg(g):
        return pd.Series({
            "Max_Level": g["Martingale_Level"].max(),
            "Trades_In_Chain": len(g),
            "Capital_Exposure": g["Amount"].sum(),
            "Win_Income": g.loc[g["Result"] == "Win", "Income"].sum(),
            "Loss_Amount": g.loc[g["Result"] == "Loss", "Amount"].sum(),
            "Start_Time": g["Open Time"].iloc[0],
            "End_Time": g["Close Time"].iloc[-1],
            "Last_Result": g["Result"].iloc[-1],
        })

    chain_summary = (
        mart_df.groupby(["Pair", "chain_id"]).apply(_chain_agg).reset_index()
    )
    chain_summary["Uses_Martingale"] = chain_summary["Max_Level"] >= 2
    chain_summary["Recovery_Time_Min"] = (
        (chain_summary["End_Time"] - chain_summary["Start_Time"]).dt.total_seconds() / 60
    )
    chain_summary["Outcome"] = np.where(
        ~chain_summary["Uses_Martingale"], "No Martingale",
        np.where(chain_summary["Last_Result"] == "Win", "Successful Recovery", "Failed Recovery"),
    )
    chain_summary["Net_Result"] = chain_summary["Win_Income"] - chain_summary["Loss_Amount"]

    martingale_chains = chain_summary[chain_summary["Uses_Martingale"]].copy()
    non_martingale_chains = chain_summary[~chain_summary["Uses_Martingale"]].copy()

    mart_df = mart_df.merge(
        chain_summary[["Pair", "chain_id", "Uses_Martingale", "Outcome"]],
        on=["Pair", "chain_id"],
        how="left",
    )
    martingale_trades_all = mart_df[mart_df["Uses_Martingale"]].copy()
    martingale_steps_only = mart_df[mart_df["Martingale_Level"] >= 2].copy()
    non_martingale_trades = mart_df[~mart_df["Uses_Martingale"]].copy()

    level_order = ["Level 1", "Level 2", "Level 3", "Level 4+"]
    level_perf = (
        martingale_trades_all.groupby("Level_Label")
        .agg(
            Total_Trades=("Result", "count"),
            Wins=("Result", lambda x: (x == "Win").sum()),
            Win_Income=("Income", lambda x: x[martingale_trades_all.loc[x.index, "Result"] == "Win"].sum()),
            Loss_Amount=("Amount", lambda x: x[martingale_trades_all.loc[x.index, "Result"] == "Loss"].sum()),
        )
        .reset_index()
    )
    level_perf["Level_Label"] = pd.Categorical(level_perf["Level_Label"], categories=level_order, ordered=True)
    level_perf = level_perf.sort_values("Level_Label")
    level_perf["Win_Rate"] = (level_perf["Wins"].astype(int) / level_perf["Total_Trades"] * 100).round(2)
    level_perf["Net"] = (level_perf["Win_Income"] - level_perf["Loss_Amount"]).round(2)
    level_perf.index = range(1, len(level_perf) + 1)

    return dict(
        mart_df=mart_df,
        martingale_chains=martingale_chains,
        non_martingale_chains=non_martingale_chains,
        martingale_trades_all=martingale_trades_all,
        martingale_steps_only=martingale_steps_only,
        non_martingale_trades=non_martingale_trades,
        level_perf=level_perf,
        level_order=level_order,
        total_trades=total_trades,
    )


def render_martingale(data: dict):
    render_tip_banner("Small losses feel safe until they become one big collapse.", accent="#7F1D1D")

    st.write("---")
    st.write("## 🎯 Martingale Strategy Analysis")

    martingale_chains = data["martingale_chains"]
    martingale_steps_only = data["martingale_steps_only"]
    martingale_trades_all = data["martingale_trades_all"]
    non_martingale_trades = data["non_martingale_trades"]
    level_perf = data["level_perf"]
    level_order = data["level_order"]
    total_trades = data["total_trades"]

    # 1. Overview
    st.write("### 1️⃣ Martingale Overview")
    total_mart_trades = len(martingale_steps_only)
    total_mart_sequences = len(martingale_chains)
    pct_using_martingale = round((total_mart_trades / total_trades) * 100, 2) if total_trades else 0
    max_level_reached = int(martingale_chains["Max_Level"].max()) if not martingale_chains.empty else 0

    mo1, mo2, mo3, mo4 = st.columns(4)
    mo1.metric("Total Martingale Trades", total_mart_trades)
    mo2.metric("Total Martingale Sequences", total_mart_sequences)
    mo3.metric("% Trades Using Martingale", f"{pct_using_martingale}%")
    mo4.metric("Max Martingale Level Reached", max_level_reached)

    # 2. Level Performance
    st.write("### 2️⃣ Martingale Level Performance")
    st.dataframe(level_perf[["Level_Label", "Total_Trades", "Wins", "Win_Rate", "Net"]], use_container_width=True, hide_index=True)

    # 3. Recovery
    st.write("### 3️⃣ Recovery Performance")
    successful_recoveries = int((martingale_chains["Outcome"] == "Successful Recovery").sum())
    failed_recoveries = int((martingale_chains["Outcome"] == "Failed Recovery").sum())
    recovery_success_rate = (
        round(successful_recoveries / (successful_recoveries + failed_recoveries) * 100, 2)
        if (successful_recoveries + failed_recoveries) else 0
    )
    avg_recovery_time = (
        round(martingale_chains.loc[martingale_chains["Outcome"] == "Successful Recovery", "Recovery_Time_Min"].mean(), 2)
        if successful_recoveries else 0
    )
    rp1, rp2, rp3, rp4 = st.columns(4)
    rp1.metric("Successful Recoveries", successful_recoveries)
    rp2.metric("Failed Recoveries", failed_recoveries)
    rp3.metric("Recovery Success Rate", f"{recovery_success_rate}%")
    rp4.metric("Avg Recovery Time", f"{avg_recovery_time} min")

    # 4. Risk Exposure
    st.write("### 4️⃣ Risk Exposure Analysis")
    if not martingale_chains.empty:
        max_capital_exposure = round(martingale_chains["Capital_Exposure"].max(), 2)
        avg_capital_exposure = round(martingale_chains["Capital_Exposure"].mean(), 2)
        highest_risk_row = martingale_chains.loc[martingale_chains["Capital_Exposure"].idxmax()]
        highest_risk_label = f"(₹{highest_risk_row['Capital_Exposure']:.2f})"
        failed_only = martingale_chains[martingale_chains["Outcome"] == "Failed Recovery"]
        largest_martingale_loss = round(failed_only["Loss_Amount"].max(), 2) if not failed_only.empty else 0
    else:
        max_capital_exposure = avg_capital_exposure = largest_martingale_loss = 0
        highest_risk_label = "N/A"

    re1, re2, re3, re5 = st.columns(4)
    re1.metric("Max Capital Exposure", f"₹{max_capital_exposure}")
    re2.metric("Avg Capital Exposure", f"₹{avg_capital_exposure}")
    re3.metric("Highest Risk Sequence", highest_risk_label)
    re5.metric("Largest Martingale Loss", f"₹{largest_martingale_loss}")

    # 5. Profitability
    st.write("### 5️⃣ Profitability Analysis")
    profit_generated = round(martingale_chains["Win_Income"].sum(), 2) if not martingale_chains.empty else 0
    loss_generated = round(martingale_chains["Loss_Amount"].sum(), 2) if not martingale_chains.empty else 0
    net_martingale_result = round(profit_generated - loss_generated, 2)

    pa1, pa2, pa3 = st.columns(3)
    pa1.metric("Profit Generated by Martingale", f"+₹{profit_generated}")
    pa2.metric("Loss Generated by Martingale", f"-₹{loss_generated}")
    pa3.metric("Net Martingale Result", f"₹{net_martingale_result}")

    level_capital = (
        martingale_trades_all.groupby("Level_Label")["Amount"].sum().reindex(level_order).fillna(0)
    )
    level_perf_indexed = level_perf.set_index("Level_Label").reindex(level_order)
    roi_by_level = (level_perf_indexed["Net"] / level_capital.replace(0, np.nan) * 100).round(2).fillna(0)
    roi_df = pd.DataFrame({"Level": level_order, "ROI %": roi_by_level.values})
    st.write("**ROI by Martingale Level**")
    st.dataframe(roi_df, use_container_width=True, hide_index=True)

    # 6. Sequence Analysis
    st.write("### 6️⃣ Sequence Analysis")
    if not martingale_chains.empty:
        longest_chain = int(martingale_chains["Trades_In_Chain"].max())
        avg_sequence_length = round(martingale_chains["Trades_In_Chain"].mean(), 2)
        most_common_level = martingale_steps_only["Level_Label"].mode().iloc[0] if not martingale_steps_only.empty else "N/A"
    else:
        longest_chain = avg_sequence_length = 0
        most_common_level = "N/A"

    sa1, sa2, sa3 = st.columns(3)
    sa1.metric("Longest Martingale Chain", longest_chain)
    sa2.metric("Avg Sequence Length", avg_sequence_length)
    sa3.metric("Most Common Martingale Level", most_common_level)

    render_martingale_charts(martingale_steps_only, level_order)

    # 7. Behavioral Analysis
    st.write("### 7️⃣ Behavioral Analysis")
    mart_df = data["mart_df"]
    level1_triggers = mart_df[(mart_df["Martingale_Level"] == 1) & (mart_df["Uses_Martingale"]) & (mart_df["Result"] == "Loss")]
    after_single_loss = int((level1_triggers["Loss_Position_In_Streak"] == 1).sum())
    after_loss_streak = int((level1_triggers["Loss_Position_In_Streak"] > 1).sum())
    during_revenge = int((level1_triggers["Is_Revenge_Trading"] == True).sum())

    martingale_chains["Usage_Type"] = np.where(martingale_chains["Max_Level"] >= 4, "Aggressive", "Controlled")
    aggressive_count = int((martingale_chains["Usage_Type"] == "Aggressive").sum())
    controlled_count = int((martingale_chains["Usage_Type"] == "Controlled").sum())

    ba1, ba2, ba3 = st.columns(3)
    ba1.metric("Martingale After Single Loss", after_single_loss)
    ba2.metric("Martingale After Loss Streak", after_loss_streak)
    ba3.metric("Martingale During Revenge Trading", during_revenge)

    ba4, ba5 = st.columns(2)
    ba4.metric("Aggressive Usage (Level 4+)", aggressive_count)
    ba5.metric("Controlled Usage (Level 2-3)", controlled_count)

    # 8. Performance Comparison
    st.write("### 8️⃣ Performance Comparison: Martingale vs Non-Martingale")

    def _group_stats(g):
        total = len(g)
        wins = (g["Result"] == "Win").sum()
        win_rate = round(wins / total * 100, 2) if total else 0
        net = round(g.loc[g["Result"] == "Win", "Income"].sum() - g.loc[g["Result"] == "Loss", "Amount"].sum(), 2)
        avg_stake = round(g["Amount"].mean(), 2) if total else 0
        return total, wins, win_rate, net, avg_stake

    m_total, m_wins, m_win_rate, m_net, m_avg_stake = _group_stats(martingale_trades_all)
    n_total, n_wins, n_win_rate, n_net, n_avg_stake = _group_stats(non_martingale_trades)

    comparison_df = pd.DataFrame({
        "Metric": ["Total Trades", "Win Rate %", "Net P/L (₹)", "Avg Stake / Trade (₹) — Risk"],
        "Martingale": [m_total, m_win_rate, m_net, m_avg_stake],
        "Non-Martingale": [n_total, n_win_rate, n_net, n_avg_stake],
    })
    st.dataframe(comparison_df, use_container_width=True, hide_index=True)

    render_martingale_charts(martingale_steps_only, level_order, comparison=(m_win_rate, n_win_rate))

    # 9. Key Findings
    st.write("### 9️⃣ Key Findings")
    level_perf_no1 = level_perf[level_perf["Level_Label"] != "Level 1"]
    if not level_perf_no1.empty:
        best_level_row = level_perf_no1.loc[level_perf_no1["Net"].idxmax()]
        worst_level_row = level_perf_no1.loc[level_perf_no1["Net"].idxmin()]
        best_level = f"{best_level_row['Level_Label']} (₹{best_level_row['Net']})"
        worst_level = f"{worst_level_row['Level_Label']} (₹{worst_level_row['Net']})"
    else:
        best_level = worst_level = "N/A"

    if not martingale_chains.empty:
        by_max_level = (
            martingale_chains.groupby("Max_Level")
            .agg(
                Success_Rate=("Outcome", lambda x: (x == "Successful Recovery").mean() * 100),
                Avg_Exposure=("Capital_Exposure", "mean"),
            )
            .reset_index()
        )
        safest_row = by_max_level.loc[by_max_level["Success_Rate"].idxmax()]
        riskiest_row = by_max_level.loc[by_max_level["Success_Rate"].idxmin()]
        safest_pattern = f"Recover by Level {int(safest_row['Max_Level'])} ({safest_row['Success_Rate']:.1f}% success)"
        riskiest_pattern = f"Chains reaching Level {int(riskiest_row['Max_Level'])} ({riskiest_row['Success_Rate']:.1f}% success)"
    else:
        safest_pattern = riskiest_pattern = "N/A"

    kf1, kf2 = st.columns(2)
    kf1.metric("Best Martingale Level", best_level)
    kf2.metric("Worst Martingale Level", worst_level)

    kf3, kf4 = st.columns(2)
    kf3.metric("Safest Recovery Pattern", safest_pattern)
    kf4.metric("Highest Risk Pattern", riskiest_pattern)
