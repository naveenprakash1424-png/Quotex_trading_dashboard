import pandas as pd


def load_data(uploaded_file) -> pd.DataFrame:
    df = pd.read_csv(uploaded_file)

    df["Open Time"] = pd.to_datetime(df["Open time"])
    df["Close Time"] = pd.to_datetime(df["Close Time"])
    df["Open Price"] = pd.to_numeric(df["Open Price"])
    df["Close Price"] = pd.to_numeric(df["Close Price"])
    df["income"] = pd.to_numeric(df["Income"], errors="coerce")

    df["Pair"] = df["Info"]
    df["duration_sec"] = (df["Close Time"] - df["Open Time"]).dt.total_seconds()
    df["Day"] = df["Open Time"].dt.date
    df["Direction"] = df["Type"].str.upper()

    return df
