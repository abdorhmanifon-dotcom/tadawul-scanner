
import yfinance as yf
import pandas as pd


def get_stock_data(symbol, interval="1h", period="3mo"):
    periods = [period]

    if interval == "1h":
        periods += ["500d", "365d", "180d"]

    for p in periods:
        try:
            data = yf.download(
                symbol,
                interval=interval,
                period=p,
                auto_adjust=False,
                progress=False
            )

            if data is None or data.empty:
                continue

            if isinstance(data.columns, pd.MultiIndex):
                data.columns = data.columns.get_level_values(0)

            data = data.rename(columns=str.lower)

            cols = [
                c for c in
                ("open", "high", "low", "close", "volume")
                if c in data.columns
            ]

            data = data[cols].dropna(
                subset=["open", "high", "low", "close"]
            )

            if not data.empty:
                return data

        except Exception as error:
            print(f"Data error for {symbol} ({p}): {error}")

    return None
