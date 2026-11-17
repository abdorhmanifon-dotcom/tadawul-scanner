
import yfinance as yf
import pandas as pd


def get_stock_data(symbol, interval="1h", period="3mo"):
    try:
        stock = yf.Ticker(symbol)

        data = stock.history(
            period=period,
            interval=interval,
            auto_adjust=False
        )

        if data.empty:
            return None

        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        data.columns = [
            str(col).lower() for col in data.columns
        ]

        return data

    except Exception as error:
        print(f"Data error for {symbol}: {error}")
        return None
