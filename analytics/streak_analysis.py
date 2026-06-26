import numpy as np
import pandas as pd


def compute_streak_stats(df: pd.DataFrame) -> dict:
    streak_df = df.sort_values(["Pair", "Open Time"]).copy()
    streak_df["Result"] = np.where(streak_df["Income"] > 0, "Win", "Loss")
    streak_df["prev_result"] = streak_df.groupby("Pair")["Result"].shift()
    streak_df["streak_change"] = (streak_df["Result"] != streak_df["prev_result"]).astype(int)
    streak_df["streak_id"] = streak_df.groupby("Pair")["streak_change"].cumsum()

    streak_summary = (
        streak_df.groupby(["Pair", "streak_id"])
        .agg(
            Result=("Result", "first"),
            Streak_Length=("Result", "count"),
            Streak_Income=("Income", "sum"),
            Streak_Amount=("Amount", "sum"),
            Start_Time=("Open Time", "first"),
            End_Time=("Open Time", "last"),
        )
        .reset_index()
    )
    streak_summary["Streak_Net"] = np.where(
        streak_summary["Result"] == "Win",
        streak_summary["Streak_Income"],
        -streak_summary["Streak_Amount"],
    )

    pair_streak_stats = (
        streak_summary.groupby(["Pair", "Result"])["Streak_Length"]
        .max()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ["Win", "Loss"]:
        if col not in pair_streak_stats.columns:
            pair_streak_stats[col] = 0
    pair_streak_stats = pair_streak_stats.rename(
        columns={"Win": "Max_Win_Streak", "Loss": "Max_Loss_Streak"}
    )

    pair_money_stats = (
        streak_summary.groupby(["Pair", "Result"])
        .agg(Total_Income=("Streak_Income", "sum"), Total_Amount=("Streak_Amount", "sum"))
        .reset_index()
    )
    profit_in_wins = (
        pair_money_stats[pair_money_stats["Result"] == "Win"][["Pair", "Total_Income"]]
        .rename(columns={"Total_Income": "Total_Profit_In_Win_Streaks"})
    )
    loss_in_losses = (
        pair_money_stats[pair_money_stats["Result"] == "Loss"][["Pair", "Total_Amount"]]
        .rename(columns={"Total_Amount": "Total_Loss_In_Loss_Streaks"})
    )
    pair_streak_stats = (
        pair_streak_stats
        .merge(profit_in_wins, on="Pair", how="left")
        .merge(loss_in_losses, on="Pair", how="left")
        .fillna(0)
    )

    def classify_loss_streak(row):
        if row["Result"] != "Loss":
            return "Normal"
        elif row["Streak_Length"] > 6:
            return "Extreme Level"
        elif row["Streak_Length"] >= 4:
            return "Revenge Trading"
        else:
            return "Normal"

    streak_summary["Loss_Streak_Severity"] = streak_summary.apply(classify_loss_streak, axis=1)
    streak_summary["Is_Revenge_Trading"] = streak_summary["Loss_Streak_Severity"] == "Revenge Trading"
    streak_summary["Is_Extreme_Level"] = streak_summary["Loss_Streak_Severity"] == "Extreme Level"

    streak_df = streak_df.merge(
        streak_summary[["Pair", "streak_id", "Loss_Streak_Severity"]],
        on=["Pair", "streak_id"],
        how="left",
    )
    streak_df = streak_df.merge(
        streak_summary[["Pair", "streak_id", "Is_Revenge_Trading"]],
        on=["Pair", "streak_id"],
        how="left",
    )

    return dict(
        streak_df=streak_df,
        streak_summary=streak_summary,
        pair_streak_stats=pair_streak_stats,
    )
