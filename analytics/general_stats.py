import streamlit as st
import pandas as pd


def compute_general_stats(df: pd.DataFrame) -> dict:
    total_trades = len(df)
    total_wins = int((df["Income"] > 0).sum())
    total_losses = int((df["Income"] == 0).sum())
    win_rate = round((total_wins / total_trades) * 100, 2) if total_trades else 0
    loss_rate = round((total_losses / total_trades) * 100, 2) if total_trades else 0

    total_profit_earned = (
        df.loc[df["Income"] > 0, "Income"] - df.loc[df["Income"] > 0, "Amount"]
    ).sum()
    total_amount_lost = df.loc[df["Income"] == 0, "Amount"].sum()
    net_pl = round(total_profit_earned - total_amount_lost, 2)

    avg_profit_per_win = df.loc[df["Income"] > 0, "Income"].mean() if total_wins else 0
    avg_loss_per_loss = df.loc[df["Income"] == 0, "Amount"].mean() if total_losses else 0
    risk_reward_ratio = round(avg_profit_per_win / avg_loss_per_loss, 2) if avg_loss_per_loss else 0
    trading_days = df["Day"].nunique()

    return dict(
        total_trades=total_trades,
        total_wins=total_wins,
        total_losses=total_losses,
        win_rate=win_rate,
        loss_rate=loss_rate,
        total_profit_earned=total_profit_earned,
        total_amount_lost=total_amount_lost,
        net_pl=net_pl,
        avg_profit_per_win=avg_profit_per_win,
        avg_loss_per_loss=avg_loss_per_loss,
        risk_reward_ratio=risk_reward_ratio,
        trading_days=trading_days,
    )


def render_general_stats(g: dict):
    st.write("## 📊 General Data")

    g1, g2, g3, g4 = st.columns(4)
    g1.metric("Total Trades", g["total_trades"])
    g2.metric("Total Wins", g["total_wins"])
    g3.metric("Total Losses", g["total_losses"])
    g4.metric("Win Rate", f"{g['win_rate']}%")

    g5, g6, g7, g8 = st.columns(4)
    g5.metric("Loss Rate", f"{g['loss_rate']}%")
    g6.metric("Total Profit Earned", f"+₹{g['total_profit_earned']:.2f}")
    g7.metric("Total Amount Lost", f"-₹{g['total_amount_lost']:.2f}")
    g8.metric("Net Profit / Loss", f"₹{g['net_pl']}")

    g9, g10, g11, g12 = st.columns(4)
    g9.metric("Avg Profit per Win", f"₹{g['avg_profit_per_win']:.2f}")
    g10.metric("Avg Loss per Loss", f"₹{g['avg_loss_per_loss']:.2f}")
    g11.metric("Risk-Reward Ratio", g["risk_reward_ratio"])
    g12.metric("Trading Days", g["trading_days"])
