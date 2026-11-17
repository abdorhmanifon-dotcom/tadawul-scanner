import yfinance as yf


def get_stock_data(symbol, period="3mo", interval="1h"):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(
            period=period,
            interval=interval,
            auto_adjust=False
        )

        if data.empty:
            return None

        return data

    except Exception as error:
        print(f"Data error for {symbol}: {error}")
        return None
