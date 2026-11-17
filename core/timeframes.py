
import numpy as np
import pandas as pd


AGG = {
    "open": "first",
    "high": "max",
    "low": "min",
    "close": "last"
}


def to_tz(df, tz):
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_localize(tz) if idx.tz is None else idx.tz_convert(tz)

    df = df.copy()
    df.index = idx
    df.index.name = "time"

    return df


def resample_session(df, minutes, start_min):
    idx = df.index
    naive = idx.tz_localize(None)

    mins = naive.hour * 60 + naive.minute - start_min
    bucket = np.floor_divide(np.asarray(mins), minutes)

    start = (
        naive.normalize()
        + pd.to_timedelta(start_min + bucket * minutes, unit="m")
    )

    g = df.groupby(np.asarray(start)).agg(AGG)
    g.index = pd.DatetimeIndex(g.index).tz_localize(idx.tz)
    g.index.name = "time"

    return g


def weekly_from_daily(d, anchor):
    w = (
        d.resample(anchor, closed="right", label="right")
        .agg(AGG)
        .dropna()
    )

    w.index = w.index - pd.Timedelta(days=4)

    return w

PERIODS = {
    "5m": "60d",
    "15m": "60d",
    "30m": "60d",
    "1h": "730d"
}

SECS = {
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600
}

NAMES = {
    "5m": "5د",
    "15m": "15د",
    "30m": "30د",
    "1h": "1س"
}

HTF = [
    ("1h", "1س", 3600),
    ("4h", "4س", 14400),
    ("D", "يومي", 86400),
    ("W", "أسبوعي", 604800)
]

TF_RANK = {
    lab: k for k, (_, lab, _) in enumerate(HTF)
}
