import time

from core.data import get_stock_data


_CACHE = {}
DEFAULT_TTL = 900


def cached_load(
    symbol,
    interval="1h",
    period="3mo",
    loader=get_stock_data,
    ttl=DEFAULT_TTL
):
    key = (symbol, interval, period)
    now = time.time()

    cached = _CACHE.get(key)

    if cached is not None:
        saved_at, data = cached

        if now - saved_at < ttl:
            return data.copy() if data is not None else None

    data = loader(symbol, interval, period)

    if data is None or data.empty:
        return None

    _CACHE[key] = (now, data.copy())

    return data.copy()


def clear_cache():
    _CACHE.clear()
