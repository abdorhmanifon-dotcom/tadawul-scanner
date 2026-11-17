
import numpy as np
import pandas as pd

from core.data import get_stock_data
from core.timeframes import SECS, PERIODS, to_tz
from core.levels import atr_series, build_levels
from core.candles import marubozu_flags
from core.events import (
    htf_break_events,
    fake_events,
    role_events,
    rejection_events,
    tidy
)


def run_symbol(ticker, name, config, loader=get_stock_data):
    raw = loader(
        ticker,
        config.CHART_INTERVAL,
        PERIODS[config.CHART_INTERVAL]
    )

    if raw is None or len(raw) < 100:
        print(f"⚠️ لا توجد بيانات كافية لـ {ticker}")
        return None, None

    df = to_tz(raw, config.TIMEZONE)

    step = pd.Timedelta(
        seconds=SECS[config.CHART_INTERVAL]
    )

    df = df[
        df.index + step <= pd.Timestamp.now(tz="UTC")
    ].copy()

    if len(df) < 100:
        return None, None

    rsi_ok = np.ones(len(df), dtype=bool)

    atr_s = atr_series(df, config.ATR_LEN)
    atr = atr_s.values

    rng_ = (
        df["high"] - df["low"]
    ).replace(0, np.nan)

    df["_up"] = df["close"] >= df["low"] + 0.7 * rng_
    df["_dn"] = df["close"] <= df["low"] + 0.3 * rng_

    df["_body"] = (
        (df["close"] - df["open"]).abs() / rng_
    )

    if config.USE_VOLUME and "volume" in df.columns:
        df["_vr"] = (
            df["volume"]
            / df["volume"].rolling(20).mean().replace(0, np.nan)
        )
    else:
        df["_vr"] = np.nan

    df["_atr"] = atr_s

    mb, mr = marubozu_flags(
        df["open"].values,
        df["high"].values,
        df["low"].values,
        df["close"].values,
        config.MARU_BODY
    )

    df["_mb"], df["_mr"] = mb, mr

    levels = build_levels(
        df,
        ticker,
        loader,
        config
    )

    events = []

    for label, secs, lv in levels:
        events += htf_break_events(df, lv, label)

        events += fake_events(
            df,
            lv,
            label,
            rsi_ok,
            watch_wick_only=config.WATCH_WICK_ONLY,
            max_confirm=config.MAX_CONFIRM
        )

        events += role_events(
            df,
            lv,
            label,
            atr,
            rsi_ok,
            rr_tol_atr=config.RR_TOL_ATR
        )

    events += rejection_events(
        df,
        [(lab, lv) for lab, _, lv in levels],
        rsi_ok,
        atr_len=config.ATR_LEN,
        tol_atr=config.TOL_ATR
    )

    return df, tidy(
        events,
        cooldown_bars=config.COOLDOWN_BARS,
        level_cooldown_bars=config.LEVEL_COOLDOWN_BARS
    )
